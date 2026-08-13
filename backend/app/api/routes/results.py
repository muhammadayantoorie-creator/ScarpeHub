import math
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.record import RecordResponse, PaginatedResultsResponse
from app.crud.job import get_job_by_id
from app.crud.record import (
    get_records_by_job,
    get_record_by_id,
    delete_record
)

router = APIRouter(prefix="/jobs/{job_id}/results", tags=["Scraped Results"])

def verify_job_ownership(job_id: int, user_id: int, db: Session):
    """Helper dependency/function to verify job existence and ownership."""
    job = get_job_by_id(db, job_id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scraping job with id {job_id} not found."
        )
    if job.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access results for this job."
        )
    return job

@router.get("", response_model=PaginatedResultsResponse, summary="Get Paginated Job Scraped Results")
def get_job_results(
    job_id: int,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search term across record data fields"),
    sort_by: str = Query("id", description="Sort field ('id' or 'created_at')"),
    order: str = Query("asc", description="Sort order ('asc' or 'desc')"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieve paginated scraped data records for a specific job.
    Supports substring search, sorting, and pagination.
    """
    verify_job_ownership(job_id, current_user.id, db)

    records, total = get_records_by_job(
        db,
        job_id=job_id,
        page=page,
        page_size=page_size,
        search=search,
        sort_by=sort_by,
        order=order
    )

    total_pages = math.ceil(total / page_size) if total > 0 else 0

    return PaginatedResultsResponse(
        job_id=job_id,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        results=records
    )

@router.get("/{record_id}", response_model=RecordResponse, summary="Get Single Scraped Record")
def get_single_record(
    job_id: int,
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieve a single scraped data record by ID.
    """
    verify_job_ownership(job_id, current_user.id, db)

    record = get_record_by_id(db, record_id=record_id)
    if not record or record.job_id != job_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Record with id {record_id} not found under job #{job_id}."
        )

    return record

@router.delete("/{record_id}", status_code=status.HTTP_200_OK, summary="Delete Single Scraped Record")
def delete_single_record(
    job_id: int,
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a specific scraped record.
    """
    verify_job_ownership(job_id, current_user.id, db)

    record = get_record_by_id(db, record_id=record_id)
    if not record or record.job_id != job_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Record with id {record_id} not found under job #{job_id}."
        )

    delete_record(db, record_id=record_id)
    return {"message": f"Record #{record_id} deleted successfully."}
