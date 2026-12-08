import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import JobStatus
from app.schemas.job import JobCreate, JobRead
from app.services import job_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobRead, status_code=201)
def submit_job(data: JobCreate, db: Session = Depends(get_db)):
    job = job_service.create_job(db, data)
    logger.info("Job created id=%s type=%s", job.id, job.job_type)
    return job


@router.get("", response_model=list[JobRead])
def list_jobs(
    status: JobStatus | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    return job_service.list_jobs(db, status=status, limit=limit, offset=offset)


@router.get("/{job_id}", response_model=JobRead)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = job_service.get_job(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job
@router.post("/{job_id}/cancel", response_model=JobRead)
def cancel_job(job_id: uuid.UUID, db: Session = Depends(get_db)):
    try:
        job = job_service.cancel_job(db, job_id)
    except job_service.JobNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found")
    except job_service.InvalidJobStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    logger.info("Job cancelled id=%s", job_id)
    return job