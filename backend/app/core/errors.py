from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, Request

from app.core.logging import request_id_var


@dataclass(frozen=True)
class ApiError:
    code: str
    message: str
    field: str | None = None


class ApiException(HTTPException):
    def __init__(
        self,
        *,
        status_code: int,
        error: ApiError,
    ) -> None:
        super().__init__(status_code=status_code, detail=error)


def format_api_error(request: Request, exc: ApiException) -> dict[str, Any]:
    # request_id is injected into logs; for responses we keep the same value.
    req_id = request_id_var.get() or "-"
    err: ApiError = exc.detail  # type: ignore[assignment]
    return {
        "success": False,
        "message": err.message,
        "errors": [
            {
                "code": err.code,
                "message": err.message,
                "field": err.field,
                "request_id": req_id,
            }
        ],
    }

