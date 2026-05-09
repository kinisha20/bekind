from __future__ import annotations

from typing import Any


def success(
    *,
    data: Any = None,
    message: str = "",
    pagination: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if pagination is None:
        pagination = {}
    return {"success": True, "data": data, "message": message, "pagination": pagination}

