import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import Job, JobStatus
from app.schemas.job import JobCreate
import logging

import redis

from app.queue.job_queue import enqueue_job

logger = logging.getLogger(__name__)

class JobNotFoundError(Exception):
    pass


class InvalidJobStateError(Exception):
    pass


CANCELLABLE_STATUSES = (
    JobStatus.PENDING.value,
    JobStatus.RETRYING.value,
)


def create_job(db: Session, data: JobCreate) -> Job:
    job = Job(
        job_type=data.job_type,
        payload=data.payload,
        max_attempts=data.max_attempts,
    )
    if data.run_at is not None:
        job.run_at = data.run_at
    db.add(job)
    db.commit()
    db.refresh(job)
    try:
        enqueue_job(job.id, job.run_at)
    except redis.RedisError:
        logger.exception(
            "Failed to enqueue job id=%s; it stays PENDING in the database", job.id
        )
    return job


def get_job(db: Session, job_id: uuid.UUID) -> Job | None:
    return db.get(Job, job_id)


def list_jobs(
    db: Session,
    status: JobStatus | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Job]:
    stmt = select(Job).order_by(Job.created_at.desc()).limit(limit).offset(offset)
    if status is not None:
        stmt = stmt.where(Job.status == status.value)
    return list(db.scalars(stmt))

def cancel_job(db: Session, job_id: uuid.UUID) -> Job:
    result = db.execute(
        update(Job)
        .where(
            Job.id == job_id,
            Job.status.in_(CANCELLABLE_STATUSES),
        )
        .values(
            status=JobStatus.CANCELLED.value,
            finished_at=func.now(),
        )
    )
    db.commit()

    if result.rowcount == 0:
        job = db.get(Job, job_id)

        if job is None:
            raise JobNotFoundError(str(job_id))

        raise InvalidJobStateError(
            f"Cannot cancel a job in status {job.status}"
        )

    return db.get(Job, job_id)