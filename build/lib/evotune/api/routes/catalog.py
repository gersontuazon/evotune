"""Health and public engine/provider descriptors."""
from fastapi import APIRouter, Request
from sqlalchemy import text

from evotune import __version__
from evotune.api.schemas.security import redact
from evotune.engines import available_engines
from evotune.runtime import registry

router = APIRouter(tags=["catalog"])


@router.get("/health")
def health(request: Request):
    with request.app.state.database.transaction() as session:
        session.execute(text("SELECT 1"))
    return {"status": "ok", "version": __version__, "db": "ok"}


@router.get("/v1/engines")
def engines():
    return {"engines": [
        engine | {"priority": "P1" if engine["experimental"] else "P0"}
        for engine in available_engines()
    ]}


def mock_status():
    mock = registry.get_provider("mock")
    return {
        "name": "mock", "available": True, "is_paid": False, "local": True,
        "capabilities": mock.capabilities().model_dump(mode="json"),
        "models": [model.model_dump(mode="json") for model in mock.list_models()],
    }


@router.get("/v1/providers")
def providers():
    status = getattr(registry, "provider_status", None)
    names = registry.available_providers()
    reported = {}
    if status:
        try:
            result = status()
            if isinstance(result, dict):
                result = result["providers"]
            reported = {entry["name"]: entry for entry in result}
        except Exception:
            # Registry probes are best-effort, even when an optional adapter fails.
            pass
    descriptions = []
    for name in names:
        defaults = {"name": name, "available": False, "is_paid": name == "litellm",
                    "local": name != "litellm", "capabilities": None, "models": []}
        entry = defaults | reported.get(name, {})
        if name == "mock":
            entry.update(mock_status())
        descriptions.append(entry)
    return {"providers": redact(descriptions)}
