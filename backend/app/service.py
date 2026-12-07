from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
import logging
from time import perf_counter
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.database import DatabaseConfig, connect
from app.logging_config import setup_logging


def create_service(
    title: str,
    prefix: str,
    config: DatabaseConfig | None = None,
    startup: Callable[[DatabaseConfig], None] | None = None,
) -> FastAPI:
    service_name = prefix.rstrip("/").rsplit("/", 1)[-1]
    logger = setup_logging(service_name)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        app.state.database = config or DatabaseConfig.from_env()
        if startup is not None:
            startup(app.state.database)
        yield

    app = FastAPI(
        title=title, version="2.0.0", lifespan=lifespan,
        docs_url=f"{prefix}/docs", redoc_url=None,
        openapi_url=f"{prefix}/openapi.json",
    )

    @app.middleware("http")
    async def headers_and_origin(request: Request, call_next):
        request_id = uuid4().hex
        request.state.request_id = request_id
        started = perf_counter()
        origin = request.headers.get("origin")
        try:
            if request.method not in {"GET", "HEAD", "OPTIONS"} and origin:
                source = urlsplit(origin)
                if source.scheme not in {"http", "https"} or source.netloc.lower() != request.headers.get("host", "").lower():
                    response = JSONResponse(status_code=403, content={"detail": "Cross-origin changes are not allowed."})
                else:
                    response = await call_next(request)
            else:
                response = await call_next(request)
        except Exception:
            logger.exception(
                "Request failed",
                extra={
                    "event": "http_request",
                    "request_id": request_id,
                    "method": request.method,
                    "endpoint": request.url.path,
                    "actor_id": getattr(request.state, "actor_id", None),
                    "actor_role": getattr(request.state, "actor_role", "anonymous"),
                    "duration_ms": round((perf_counter() - started) * 1000, 2),
                },
            )
            raise

        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Request-ID"] = request_id
        status_code = response.status_code
        level = logging.INFO if status_code < 400 else logging.WARNING if status_code < 500 else logging.ERROR
        logger.log(
            level,
            "HTTP request completed",
            extra={
                "event": "http_request",
                "request_id": request_id,
                "method": request.method,
                "endpoint": request.url.path,
                "status_code": status_code,
                "actor_id": getattr(request.state, "actor_id", None),
                "actor_role": getattr(request.state, "actor_role", "anonymous"),
                "duration_ms": round((perf_counter() - started) * 1000, 2),
            },
        )
        return response

    @app.get(f"{prefix}/health")
    def health() -> dict[str, str]:
        with connect(app.state.database) as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return {"status": "ok"}

    return app

