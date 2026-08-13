from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.job import JobStatus
from app.crud.job import get_job_statistics, get_jobs_by_user, get_job_by_id

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/dashboard", summary="Dashboard Analytics Overview")
def get_dashboard_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get aggregate dashboard metrics, chart series, and recent jobs for the current user.
    """
    stats = get_job_statistics(db, user_id=current_user.id)
    all_jobs = get_jobs_by_user(db, user_id=current_user.id, skip=0, limit=100)

    recent_jobs_data = [
        {
            "id": j.id,
            "url": j.url,
            "status": j.status,
            "total_records": j.total_records,
            "created_at": j.created_at
        }
        for j in all_jobs[:5]
    ]

    # Chart 1: Jobs by Status
    jobs_by_status = {
        "pending": stats.pending_jobs,
        "running": stats.running_jobs,
        "completed": stats.successful_jobs,
        "failed": stats.failed_jobs,
    }

    # Chart 2: Records Scraped per Job (last 10 jobs)
    records_per_job = [
        {
            "job_id": j.id,
            "label": f"Job #{j.id}",
            "records": j.total_records or 0
        }
        for j in reversed(all_jobs[:10])
    ]

    # Chart 3: Jobs over time (group by date string YYYY-MM-DD for past 7 days)
    date_counts: Dict[str, int] = {}
    today = datetime.now().date()
    for d in range(6, -1, -1):
        day_str = (today - timedelta(days=d)).strftime("%Y-%m-%d")
        date_counts[day_str] = 0

    for j in all_jobs:
        if j.created_at:
            day_str = j.created_at.strftime("%Y-%m-%d")
            if day_str in date_counts:
                date_counts[day_str] += 1

    jobs_over_time = [
        {"date": date_key, "count": count_val}
        for date_key, count_val in date_counts.items()
    ]

    # Chart 4: Success vs Failure
    success_vs_failure = {
        "successful": stats.successful_jobs,
        "failed": stats.failed_jobs,
    }

    return {
        "user_id": current_user.id,
        "total_jobs": stats.total_jobs,
        "successful_jobs": stats.successful_jobs,
        "failed_jobs": stats.failed_jobs,
        "running_jobs": stats.running_jobs,
        "pending_jobs": stats.pending_jobs,
        "total_records_scraped": stats.total_records_scraped,
        "recent_jobs": recent_jobs_data,
        "charts": {
            "jobs_by_status": jobs_by_status,
            "records_per_job": records_per_job,
            "jobs_over_time": jobs_over_time,
            "success_vs_failure": success_vs_failure,
        }
    }

@router.get("/jobs/{job_id}", summary="Single Job Analytics Details")
def get_job_analytics(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Calculate performance analytics for a specific scraping job (duration, speed, status).
    """
    job = get_job_by_id(db, job_id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job #{job_id} not found."
        )

    if job.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view analytics for this job."
        )

    duration_seconds = 0.0
    if job.started_at and job.completed_at:
        duration_seconds = max(0.0, (job.completed_at - job.started_at).total_seconds())

    records_per_second = 0.0
    if duration_seconds > 0 and job.total_records > 0:
        records_per_second = round(job.total_records / duration_seconds, 2)

    return {
        "job_id": job.id,
        "url": job.url,
        "status": job.status,
        "total_records": job.total_records,
        "duration_seconds": round(duration_seconds, 2),
        "records_per_second": records_per_second,
        "started_at": job.started_at,
        "completed_at": job.completed_at,
        "error_message": job.error_message
    }
