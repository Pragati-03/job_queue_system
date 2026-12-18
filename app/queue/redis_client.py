from functools import lru_cache

import redis

from app.config import settings


@lru_cache(maxsize=1)
def get_redis() -> redis.Redis:
    if not settings.redis_url:
        raise RuntimeError("JQ_REDIS_URL is not set")
    return redis.Redis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=10,
    )