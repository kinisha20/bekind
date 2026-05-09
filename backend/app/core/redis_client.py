from __future__ import annotations

from typing import Any

import redis

from app.core.settings import get_settings


class RedisClient:
    def __init__(self) -> None:
        s = get_settings()
        self._client = redis.from_url(s.redis_url, decode_responses=True)

    def get(self, key: str) -> str | None:
        return self._client.get(key)

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        self._client.set(key, value, ex=ttl_seconds)

    def delete(self, key: str) -> None:
        self._client.delete(key)

    def incr(self, key: str, amount: int = 1, ttl_seconds: int | None = None) -> int:
        # Keep behaviour simple for correctness: refresh TTL on every increment.
        new_val = int(self._client.incr(key, amount))
        if ttl_seconds is not None:
            self._client.expire(key, ttl_seconds)
        return new_val


_singleton: RedisClient | None = None


def get_redis() -> RedisClient:
    global _singleton
    if _singleton is None:
        _singleton = RedisClient()
    return _singleton

