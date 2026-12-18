import logging
import uuid
from datetime import datetime, timezone
import time
from app.config import settings
from app.queue.redis_client import get_redis

logger = logging.getLogger(__name__)
MOVE_DUE_SCRIPT = """
local due = redis.call('ZRANGEBYSCORE', KEYS[1], '-inf', ARGV[1], 'LIMIT', 0, ARGV[2])
for _, job_id in ipairs(due) do
    redis.call('ZREM', KEYS[1], job_id)
    redis.call('LPUSH', KEYS[2], job_id)
end
return #due
"""


def move_due_jobs(now: float | None = None, batch_size: int = 100) -> int:
    current_time = time.time() if now is None else now
    moved = get_redis().eval(
        MOVE_DUE_SCRIPT, 2, delayed_key(), ready_key(), current_time, batch_size
    )
    return int(moved)

def ready_key() -> str:
    return f"{settings.queue_prefix}:queue:ready"


def delayed_key() -> str:
    return f"{settings.queue_prefix}:queue:delayed"


def enqueue_job(job_id: uuid.UUID, run_at: datetime) -> str:
    redis_client = get_redis()
    if run_at <= datetime.now(timezone.utc):
        redis_client.lpush(ready_key(), str(job_id))
        return "ready"
    redis_client.zadd(delayed_key(), {str(job_id): run_at.timestamp()})
    return "delayed"


def dequeue_job(timeout: int = 5) -> uuid.UUID | None:
    item = get_redis().brpop(ready_key(), timeout=timeout)
    if item is None:
        return None
    _key, job_id = item
    return uuid.UUID(job_id)


def queue_sizes() -> dict[str, int]:
    redis_client = get_redis()
    return {
        "ready": redis_client.llen(ready_key()),
        "delayed": redis_client.zcard(delayed_key()),
    }