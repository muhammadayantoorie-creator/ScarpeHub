from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.job import JobStatus
from app.schemas.job import JobCreate, JobResponse
from app.crud.job import (
    create_job,
    get_job_by_id,
    get_jobs_by_user,
    delete_job,
    update_job_status
)
from app.services.job_service import run_scraping_job_background

router = APIRouter(prefix="/jobs", tags=["Scraping Jobs"])

@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED, summary="Create Scraping Job")
def create_new_job(
    job_in: JobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new web scraping job definition for the authenticated user.
    Status initializes as 'pending'.
    """
    # Normalize fields to dict for background worker payload
    fields_payload = []
    if isinstance(job_in.fields, dict):
        fields_payload = [{"name": k, "selector": v, "attribute": "text"} for k, v in job_in.fields.items()]
    else:
        fields_payload = [f.model_dump() for f in job_in.fields]

    db_job = create_job(
        db,
        user_id=current_user.id,
        url=job_in.url
    )

    # Store full configuration metadata inside job instance if needed
    return db_job

@router.get("", response_model=List[JobResponse], summary="List User Jobs")
def list_user_jobs(
    skip: int = 0,
    limit: int = 100,
    job_status: Optional[JobStatus] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieve all scraping jobs belonging to the authenticated user.
    """
    jobs = get_jobs_by_user(
        db,
        user_id=current_user.id,
        skip=skip,
        limit=limit,
        status=job_status
    )
    return jobs

@router.get("/{job_id}", response_model=JobResponse, summary="Get Single Job Details")
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieve details of a specific job owned by the authenticated user.
    """
    job = get_job_by_id(db, job_id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scraping job with id {job_id} not found."
        )
    
    if job.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this job."
        )

    return job

@router.post("/{job_id}/start", response_model=JobResponse, summary="Start Scraping Job")
def start_job(
    job_id: int,
    job_config: JobCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Start asynchronous web scraping execution for a job.
    Does NOT block HTTP response.
    """
    job = get_job_by_id(db, job_id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scraping job with id {job_id} not found."
        )
    
    if job.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to start this job."
        )

    if job.status == JobStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job is already currently running."
        )

    # Normalize fields format for ScraperConfig
    fields_payload = []
    if isinstance(job_config.fields, dict):
        fields_payload = [{"name": k, "selector": v, "attribute": "text"} for k, v in job_config.fields.items()]
    else:
        fields_payload = [f.model_dump() for f in job_config.fields]

    config_dict = {
        "url": job_config.url,
        "fields": fields_payload,
        "container_selector": job_config.container_selector,
        "pagination_selector": job_config.pagination_selector,
        "max_pages": job_config.max_pages or 1,
        "delay": job_config.delay or 1.0
    }

    # Immediately mark as pending/running and queue background execution task
    update_job_status(db, job_id=job_id, status=JobStatus.PENDING)
    background_tasks.add_task(run_scraping_job_background, job_id=job.id, config_dict=config_dict)

    db.refresh(job)
    return job

@router.delete("/{job_id}", status_code=status.HTTP_200_OK, summary="Delete Scraping Job")
def delete_user_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a scraping job and all its scraped records.
    """
    job = get_job_by_id(db, job_id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scraping job with id {job_id} not found."
        )

    if job.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this job."
        )

    delete_job(db, job_id=job_id)
    return {"message": f"Job #{job_id} successfully deleted."}
