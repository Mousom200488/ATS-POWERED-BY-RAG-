
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job import Job
from app.schemas.job import (
    JobCreate,
    JobUpdate,
    JobResponse,
)


router = APIRouter(
    prefix="/jobs",
    tags=["Jobs"],
)


@router.post(
    "/",
    response_model=JobResponse,
    status_code=201,
)
def create_job(
    payload: JobCreate,
    db: Session = Depends(get_db),
):
    job = Job(
        **payload.model_dump(),
    )

    try:
        db.add(job)
        db.commit()
        db.refresh(job)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Job creation violates a database constraint",
        )

    return job


@router.get(
    "/",
    response_model=list[JobResponse],
)
def list_jobs(
    status: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Job)

    if status:
        query = query.filter(
            Job.job_status == status.strip().upper()
        )

    return (
        query
        .order_by(Job.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get(
    "/{job_id}",
    response_model=JobResponse,
)
def get_job(
    job_id: UUID,
    db: Session = Depends(get_db),
):
    job = (
        db.query(Job)
        .filter(Job.job_id == job_id)
        .first()
    )

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    return job


@router.patch(
    "/{job_id}",
    response_model=JobResponse,
)
def update_job(
    job_id: UUID,
    payload: JobUpdate,
    db: Session = Depends(get_db),
):
    job = (
        db.query(Job)
        .filter(Job.job_id == job_id)
        .first()
    )

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    update_data = payload.model_dump(exclude_unset=True)

    # Validate the resulting experience range, including
    # values already stored in the database.
    minimum = update_data.get(
        "experience_min",
        job.experience_min,
    )

    maximum = update_data.get(
        "experience_max",
        job.experience_max,
    )

    if (
        minimum is not None
        and maximum is not None
        and maximum < minimum
    ):
        raise HTTPException(
            status_code=422,
            detail="experience_max cannot be less than experience_min",
        )

    for field, value in update_data.items():
        setattr(job, field, value)

    try:
        db.commit()
        db.refresh(job)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Job update violates a database constraint",
        )

    return job
