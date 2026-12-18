import logging
import time

import redis

from app.config import settings
from app.queue.job_queue import move_due_jobs

logger = logging.getLogger(__name__)


def run_scheduler() -> None:
    logger.info("Scheduler started, interval=%ss", settings.scheduler_interval_seconds)
    while True:
        try:
            moved = move_due_jobs()
            if moved:
                logger.info("Moved %d due job(s) to the ready queue", moved)
        except redis.RedisError:
            logger.exception("Scheduler failed to move due jobs; will retry")
        time.sleep(settings.scheduler_interval_seconds)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    try:
        run_scheduler()
    except KeyboardInterrupt:
        logger.info("Scheduler stopped")