"""Dataset ingestion and pagination."""
import csv
import io
import json
from email import policy
from email.parser import BytesParser
from pathlib import PurePath

import yaml
from fastapi import APIRouter, Query, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError
from sqlalchemy import func, select

from evotune.api.schemas import APIError, DatasetCreate, invalid
from evotune.api.schemas.security import redact
from evotune.core.evolution import split_holdout
from evotune.core.types import DatasetRecord as CoreRecord
from evotune.core.types import fingerprint
from evotune.storage.models import Dataset, DatasetRecord

router = APIRouter(prefix="/v1/datasets", tags=["datasets"])
MULTIPART_OVERHEAD = 64 * 1024


class DatasetYamlLoader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ValueError("YAML aliases are unsupported in dataset uploads")
        return super().compose_node(parent, index)


def too_large():
    return APIError(413, "payload_too_large", "Dataset exceeds the upload size limit")


async def bounded_body(request, limit):
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > limit:
            raise too_large()
        chunks.extend(chunk)
    return bytes(chunks)


def dataset_response(dataset):
    return {
        "id": dataset.id, "name": dataset.name, "split": None if dataset.split == "mixed" else dataset.split,
        "record_count": dataset.record_count, "created_at": dataset.created_at, "checksum": dataset.checksum,
    }


def csv_records(text):
    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    fields = reader.fieldnames or []
    if (not {"input", "expected"}.issubset(fields)
            or set(fields) - {"id", "input", "expected", "metadata"}
            or len(fields) != len(set(fields))):
        raise ValueError("CSV must have input and expected columns")
    for row in reader:
        if None in row or None in row.values():
            raise ValueError("CSV rows must match the header")
        if not row.get("id"):
            row.pop("id", None)
        if "metadata" in row:
            row["metadata"] = json.loads(row["metadata"]) if row["metadata"] else {}
        yield row


def multipart_dataset(content_type, body, limit):
    if "\r" in content_type or "\n" in content_type:
        raise ValueError("Invalid multipart Content-Type")
    message = BytesParser(policy=policy.default).parsebytes(
        b"Content-Type: " + content_type.encode("ascii") + b"\r\n\r\n" + body
    )
    if not message.is_multipart() or message.defects:
        raise ValueError("Malformed multipart body")
    fields = {}
    filename = None
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if (part.is_multipart() or part.defects or part.get_content_disposition() != "form-data"
                or name not in {"file", "name", "split", "holdout_fraction", "seed"} or name in fields):
            raise ValueError("Malformed dataset form fields")
        if part.get("Content-Transfer-Encoding") is not None:
            raise ValueError("Encoded multipart fields are unsupported")
        data = part.get_payload(decode=True)
        if name == "file":
            if len(data) > limit:
                raise too_large()
            filename = PurePath((part.get_filename() or "").replace("\\", "/")).name
            fields[name] = data.decode("utf-8-sig")
        else:
            fields[name] = data.decode("utf-8")
    if not filename:
        raise ValueError("A file with a supported extension is required")

    extracted = fields.pop("file")
    extension = PurePath(filename).suffix.lower()
    if extension == ".jsonl":
        records = [json.loads(line) for line in extracted.split("\n") if line.strip()]
    elif extension == ".csv":
        records = list(csv_records(extracted))
    elif extension == ".json":
        records = json.loads(extracted)
    elif extension in {".yaml", ".yml"}:
        # Justification: loader subclasses yaml.SafeLoader (plain data only) and rejects aliases.
        records = yaml.load(extracted, Loader=DatasetYamlLoader)  # nosec B506
    else:
        raise ValueError("Supported dataset extensions are .jsonl, .csv, .json, .yaml and .yml")
    if isinstance(records, dict):
        records = records.get("records")
    fields["records"] = records
    return fields, filename


def store_dataset(database, body, content_type, multipart, limit):
    try:
        data, filename = (multipart_dataset(content_type, body, limit)
                          if multipart else (json.loads(body), None))
        dataset = DatasetCreate.model_validate(data)
        # JSON storage requires finite numbers and JSON-compatible values, including YAML inputs.
        json.dumps(dataset.model_dump(), allow_nan=False)
    except ValidationError as exc:
        details = [{"loc": error["loc"], "msg": error["msg"]}
                   for error in exc.errors(include_input=False)]
        raise invalid("Invalid dataset record or fields", redact(details)) from None
    except (ValueError, TypeError, csv.Error, yaml.YAMLError, RecursionError):
        raise invalid("Invalid dataset content or unsupported file extension") from None

    name = dataset.name.strip()
    if not name:
        raise invalid("Dataset name must not be blank")
    if dataset.split and dataset.holdout_fraction is not None:
        raise invalid("Specify either split or holdout_fraction")
    records = [record.model_dump() for record in dataset.records]
    namespace = fingerprint(records)[:16]
    for index, row in enumerate(records, start=1):
        row["id"] = str(row["id"]) if row["id"] is not None else f"r-{namespace}-{index:05d}"
    if len({row["id"] for row in records}) != len(records) or any(not row["id"].strip() for row in records):
        raise invalid("Dataset record IDs must be unique and nonempty")

    split = dataset.split
    holdout_ids = set()
    if dataset.holdout_fraction is not None:
        fraction = min(dataset.holdout_fraction, (len(records) - 1) / len(records))
        _, holdout = split_holdout([CoreRecord(**row) for row in records], fraction, dataset.seed)
        holdout_ids = {row.id for row in holdout}
        split = "mixed" if holdout_ids else "dev"

    uploaded = {"name": name, "records": records, "filename": filename}
    if redact(uploaded) != uploaded:
        raise invalid("Datasets must not include configured credentials")

    with database.transaction() as session:
        row = Dataset(name=name, split=split, record_count=len(records),
                      checksum=fingerprint(records), source_filename=filename)
        session.add(row)
        session.flush()
        session.add_all([
            DatasetRecord(dataset_id=row.id, record_key=item["id"], position=index,
                          input=item["input"], expected_json=item["expected"], metadata_json=item["metadata"],
                          split=("holdout" if item["id"] in holdout_ids else "dev") if split == "mixed" else split)
            for index, item in enumerate(records)
        ])
        return dataset_response(row)


def dataset_json_schema():
    schema = DatasetCreate.model_json_schema()
    # The dataset request is parsed manually to enforce a streaming body limit.
    schema["properties"]["records"]["items"] = schema.pop("$defs")["DatasetInputRecord"]
    return schema


@router.post("", status_code=201, openapi_extra={"requestBody": {"required": True, "content": {
    "application/json": {"schema": dataset_json_schema()},
    "multipart/form-data": {"schema": {"type": "object", "required": ["file", "name"], "properties": {
        "file": {"type": "string", "format": "binary"}, "name": {"type": "string"},
        "split": {"type": "string", "enum": ["dev", "holdout"]},
        "holdout_fraction": {"type": "number"}, "seed": {"type": "integer"},
    }}},
}}})
async def create_dataset(request: Request):
    content_type = request.headers.get("content-type", "")
    media_type = content_type.split(";", 1)[0].strip().lower()
    multipart = media_type == "multipart/form-data"
    if not multipart and media_type != "application/json":
        raise invalid("Use application/json or multipart/form-data")
    limit = request.app.state.upload_limit
    body = await bounded_body(request, limit + MULTIPART_OVERHEAD if multipart else limit)
    return await run_in_threadpool(store_dataset, request.app.state.database, body, content_type, multipart, limit)


@router.get("")
def list_datasets(request: Request, limit: int = Query(50, ge=1, le=1000), offset: int = Query(0, ge=0)):
    with request.app.state.database.transaction() as session:
        rows = session.scalars(select(Dataset).order_by(Dataset.created_at.desc(), Dataset.id)
                               .limit(limit).offset(offset))
        return {"items": [dataset_response(row) for row in rows],
                "total": session.scalar(select(func.count()).select_from(Dataset))}
