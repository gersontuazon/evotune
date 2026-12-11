"""FastAPI entry point and deployment configuration."""
import logging
import os
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from evotune import __version__
from evotune.api.routes import catalog, datasets, experiments
from evotune.api.schemas.security import local_host, redact
from evotune.runtime.scheduler import Scheduler
from evotune.storage import Database

log = logging.getLogger(__name__)


def error_response(status, code, message, details=None, headers=None):
    return JSONResponse({"error": {"code": code, "message": message, "details": details}},
                        status_code=status, headers=headers)


def create_app(db_url=None):
    host = os.environ.get("EVOTUNE_HOST", "127.0.0.1")
    key = os.environ.get("EVOTUNE_API_KEY")
    if not local_host(host) and not key:
        raise RuntimeError("EVOTUNE_API_KEY is required for a non-local EVOTUNE_HOST")
    origins = [origin.strip() for origin in os.environ.get(
        "EVOTUNE_CORS_ORIGINS", "http://localhost:3000"
    ).split(",") if origin.strip()]
    if "*" in origins:
        raise RuntimeError("EVOTUNE_CORS_ORIGINS requires explicit origins")
    requests_per_minute = int(os.environ.get("EVOTUNE_RATE_LIMIT_PER_MINUTE", "60"))
    max_upload = int(float(os.environ.get("EVOTUNE_MAX_UPLOAD_MB", "5")) * 1024 * 1024)
    retention = os.environ.get("EVOTUNE_RETENTION_DAYS")
    retention_days = float(retention) if retention is not None else None
    if max_upload <= 0 or requests_per_minute < 1 or (retention_days is not None and retention_days < 0):
        raise RuntimeError("Invalid EvoTune server limits")

    @asynccontextmanager
    async def lifespan(app):
        database = Database(db_url)
        scheduler = Scheduler(database)
        try:
            database.migrate()
            app.state.database = database
            app.state.scheduler = scheduler
            scheduler.start(retention_days)
            try:
                yield
            finally:
                scheduler.close()
        finally:
            database.engine.dispose()

    app = FastAPI(title="EvoTune", version=__version__, lifespan=lifespan)
    app.state.upload_limit = max_upload
    rate_buckets = defaultdict(deque)
    last_prune = time.monotonic()

    @app.middleware("http")
    async def security(request, call_next):
        nonlocal last_prune
        supplied = request.headers.get("X-API-Key", "")
        if key and not secrets.compare_digest(supplied.encode(), key.encode()):
            return error_response(401, "unauthorized", "A valid X-API-Key is required")
        path = request.url.path.rstrip("/")
        if request.method == "POST" and path in {"/v1/datasets", "/v1/experiments"}:
            now = time.monotonic()
            if now - last_prune >= 60:
                stale = [identity for identity, times in rate_buckets.items() if times[-1] <= now - 60]
                for identity in stale:
                    del rate_buckets[identity]
                last_prune = now
            client_host = request.client.host if request.client else ""
            times = rate_buckets[client_host, path]
            while times and times[0] <= now - 60:
                times.popleft()
            if len(times) >= requests_per_minute:
                return error_response(429, "rate_limited", "Too many requests", headers={"Retry-After": "60"})
            times.append(now)
        try:
            return await call_next(request)
        except Exception:
            log.error("Unhandled API request failure")
            return error_response(500, "internal", "Internal server error")

    @app.exception_handler(HTTPException)
    async def http_error(_, exc):
        if isinstance(exc.detail, dict) and "code" in exc.detail:
            return JSONResponse({"error": redact(exc.detail)}, status_code=exc.status_code, headers=exc.headers)
        codes = {404: "not_found", 405: "method_not_allowed"}
        return error_response(exc.status_code, codes.get(exc.status_code, "http_error"),
                              redact(str(exc.detail)), headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_, exc):
        details = [{"loc": list(error["loc"]), "msg": error["msg"]} for error in exc.errors()]
        return error_response(422, "validation_error", "Request validation failed", redact(details))

    app.include_router(catalog.router)
    app.include_router(datasets.router)
    app.include_router(experiments.router)
    app.add_middleware(CORSMiddleware, allow_origins=origins,
                       allow_methods=["GET", "POST", "DELETE"], allow_headers=["Content-Type", "X-API-Key"])
    return app


def main():
    import uvicorn

    uvicorn.run(create_app(), host=os.environ.get("EVOTUNE_HOST", "127.0.0.1"),
                port=int(os.environ.get("EVOTUNE_PORT", "8000")), access_log=False)


app = create_app()
