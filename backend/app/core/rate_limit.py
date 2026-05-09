from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from fastapi import Request

from app.core.redis_client import get_redis


@dataclass(frozen=True)
class RateLimitConfig:
    limit: int
    window_seconds: int
    key_prefix: str


class RateLimitError(Exception):
    pass


def rate_limit_dependency(cfg: RateLimitConfig, key_func: Callable[[Request], str]):
    def dependency(request: Request) -> None:
        r = get_redis()
        ip_key = key_func(request)
        key = f"rate:{cfg.key_prefix}:{ip_key}"
        count = r.incr(key, 1, ttl_seconds=cfg.window_seconds)
        if count > cfg.limit:
            raise RateLimitError()

    return dependency


def request_ip(request: Request) -> str:
    # FastAPI exposes X-Forwarded-For in some setups; for local dev this is usually unset.
    xff = request.headers.get("X-Forwarded-For")
    if xff:
        return xff.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"

