from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.job import ScrapingJob, JobStatus
from app.schemas.job import JobStatistics

def utc_now():
    return datetime.now(timezone.utc)

def create_job(db: Session, user_id: int, url: str) -> ScrapingJob:
    """Create a new scraping job for a user."""
    db_job = ScrapingJob(
        user_id=user_id,
        url=url,
        status=JobStatus.PENDING
    )
    db.add(db_job)
    db.commit()
    db.refresh(db_job)
    return db_job

def get_job_by_id(db: Session, job_id: int) -> Optional[ScrapingJob]:
    """Retrieve a scraping job by ID."""
    return db.query(ScrapingJob).filter(ScrapingJob.id == job_id).first()

def get_jobs_by_user(
    db: Session, 
    user_id: int, 
    skip: int = 0, 
    limit: int = 100, 
    status: Optional[JobStatus] = None
) -> List[ScrapingJob]:
    """Retrieve jobs owned by a specific user with pagination and optional status filter."""
    query = db.query(ScrapingJob).filter(ScrapingJob.user_id == user_id)
    if status:
        query = query.filter(ScrapingJob.status == status)
    return query.order_by(ScrapingJob.created_at.desc()).offset(skip).limit(limit).all()

def update_job_status(
    db: Session, 
    job_id: int, 
    status: JobStatus, 
    error_message: Optional[str] = None, 
    total_records: Optional[int] = None
) -> Optional[ScrapingJob]:
    """Update job status, execution timestamps, error message, or total scraped count."""
    db_job = get_job_by_id(db, job_id)
    if not db_job:
        return None

    db_job.status = status
    if status == JobStatus.RUNNING and not db_job.started_at:
        db_job.started_at = utc_now()
    elif status in (JobStatus.COMPLETED, JobStatus.FAILED):
        db_job.completed_at = utc_now()
        if not db_job.started_at:
            db_job.started_at = db_job.completed_at

    if error_message is not None:
        db_job.error_message = error_message
    if total_records is not None:
        db_job.total_records = total_records

    db.commit()
    db.refresh(db_job)
    return db_job

def delete_job(db: Session, job_id: int) -> bool:
    """Delete a scraping job by ID."""
    db_job = get_job_by_id(db, job_id)
    if db_job:
        db.delete(db_job)
        db.commit()
        return True
    return False

def get_job_statistics(db: Session, user_id: Optional[int] = None) -> JobStatistics:
    """Calculate aggregate job metrics globally or per user."""
    query = db.query(ScrapingJob)
    if user_id:
        query = query.filter(ScrapingJob.user_id == user_id)

    jobs = query.all()
    total_jobs = len(jobs)
    successful_jobs = sum(1 for j in jobs if j.status == JobStatus.COMPLETED)
    failed_jobs = sum(1 for j in jobs if j.status == JobStatus.FAILED)
    running_jobs = sum(1 for j in jobs if j.status == JobStatus.RUNNING)
    pending_jobs = sum(1 for j in jobs if j.status == JobStatus.PENDING)
    total_records_scraped = sum(j.total_records for j in jobs)

    return JobStatistics(
        total_jobs=total_jobs,
        successful_jobs=successful_jobs,
        failed_jobs=failed_jobs,
        running_jobs=running_jobs,
        pending_jobs=pending_jobs,
        total_records_scraped=total_records_scraped
    )
