from __future__ import annotations

import logging
import uuid
from fastapi import FastAPI, Request, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.api.v1.router import api_router
from app.core.errors import ApiException, format_api_error
from app.core.response import success as success_resp
from app.core.logging import request_id_var, setup_logging
from app.core.settings import get_settings
from app.core.rate_limit import RateLimitError

# 1. Initialize the Limiter globally
limiter = Limiter(key_func=get_remote_address)
logger = logging.getLogger("bekind")

def create_app() -> FastAPI:
    s = get_settings()
    setup_logging(s.log_level)

    app = FastAPI(
        title="BeKind API",
        version="1.0",
        docs_url="/docs",
        redoc_url=None,
    )

    # 2. Attach Limiter to the app state and handle exceptions
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    origins = [str(x) for x in (s.cors_origins or [])]
    if not origins:
        origins = ["*"]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id_and_log_middleware(request: Request, call_next):
        rid = request.headers.get("X-Request-Id") or str(uuid.uuid4())
        token = request_id_var.set(rid)
        try:
            resp = await call_next(request)
            logger.info("%s %s -> %s", request.method, request.url.path, resp.status_code)
            return resp
        finally:
            request_id_var.reset(token)

    @app.get("/healthz")
    @app.get("/health")
    def healthz():
        return success_resp(data={"status": "ok"}, message="", pagination={})

    # Include all other routes from your router
    app.include_router(api_router)

    # --- Exception Handlers ---

    @app.exception_handler(ApiException)
    async def api_exception_handler(request: Request, exc: ApiException):
        return JSONResponse(format_api_error(request, exc), status_code=exc.status_code)

    @app.exception_handler(RateLimitError)
    async def rate_limit_exception_handler(request: Request, exc: RateLimitError):
        rid = request_id_var.get() or "-"
        return JSONResponse(
            {
                "success": False,
                "message": "Rate limit exceeded",
                "errors": [
                    {
                        "code": "rate_limited",
                        "message": "Too many requests. Please try again later.",
                        "field": None,
                        "request_id": rid,
                    }
                ],
            },
            status_code=429,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        rid = request_id_var.get() or "-"
        return JSONResponse(
            {
                "success": False,
                "message": "Validation error",
                "errors": [
                    {
                        "code": "validation_error",
                        "message": "Invalid phone number format or payload.",
                        "field": None,
                        "request_id": rid,
                    }
                ],
            },
            status_code=422, # Changed to 422 to match your NEGATIVE test requirements
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        rid = request_id_var.get() or "-"
        logger.exception("Unhandled error")
        return JSONResponse(
            {
                "success": False,
                "message": "Internal server error",
                "errors": [
                    {
                        "code": "internal_error",
                        "message": "Unexpected server failure.",
                        "field": None,
                        "request_id": rid,
                    }
                ],
            },
            status_code=500,
        )

    return app

# Module-level app instance (only when run directly; tests call create_app() themselves)
if __name__ == "__main__":  # pragma: no cover
    app = create_app()
# WSGI/ASGI entry-point used by uvicorn and Render
api = create_app()
