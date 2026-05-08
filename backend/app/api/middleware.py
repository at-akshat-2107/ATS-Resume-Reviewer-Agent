"""
Request middleware
──────────────────
RequestIDMiddleware  — generates a short correlation ID for every request,
                       injects it into both the request state and response headers,
                       and sets it in the context-var so every log line carries it.

TimingMiddleware     — logs method + path + status + wall-clock time.
                       Produces one INFO line per request — easy to grep / tail.

Usage (registered in main.py):
    app.add_middleware(TimingMiddleware)
    app.add_middleware(RequestIDMiddleware)  ← outermost, runs first
"""
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import get_logger, set_request_id

logger = get_logger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Generates a unique request ID, attaches it to the request state,
    propagates it to structured logging via context-var, and returns it
    in the X-Request-ID response header.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        set_request_id(request_id)

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class TimingMiddleware(BaseHTTPMiddleware):
    """
    Logs every request with method, path, status code, and latency.
    Skips /health and /docs to reduce noise.
    """

    _SKIP_PATHS = {"/health", "/docs", "/redoc", "/openapi.json"}

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in self._SKIP_PATHS:
            return await call_next(request)

        t0       = time.perf_counter()
        response = await call_next(request)
        elapsed  = int((time.perf_counter() - t0) * 1000)

        logger.info(
            f"{request.method} {request.url.path} → {response.status_code} | {elapsed}ms"
        )
        response.headers["X-Response-Time"] = f"{elapsed}ms"
        return response
