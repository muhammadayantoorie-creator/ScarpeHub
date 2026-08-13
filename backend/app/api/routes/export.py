import io
import csv
import json
from typing import Generator
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.crud.job import get_job_by_id
from app.crud.record import get_all_records_by_job, count_records_by_job

router = APIRouter(prefix="/jobs/{job_id}/export", tags=["Data Export"])


def verify_job_ownership(job_id: int, user_id: int, db: Session):
    """Verify that the job exists and belongs to the requesting user."""
    job = get_job_by_id(db, job_id=job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scraping job with id {job_id} not found."
        )
    if job.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to export results for this job."
        )
    return job


def sanitize_csv_value(val: any) -> any:
    """
    Sanitize text values against CSV Formula Injection (Excel Macro / Formula Execution).
    Prepend a single quote if string begins with =, +, -, @, \\t, or \\r.
    """
    if isinstance(val, str) and val.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{val}"
    return val


def _generate_csv(records) -> Generator[str, None, None]:
    """
    Generator that yields CSV content row-by-row for memory-efficient streaming.
    Applies CSV Formula Injection sanitization to all exported values.
    """
    if not records:
        yield ""
        return

    # Collect all unique field names across all records for the header
    fieldnames = []
    seen = set()
    for rec in records:
        if rec.data and isinstance(rec.data, dict):
            for key in rec.data.keys():
                if key not in seen:
                    fieldnames.append(key)
                    seen.add(key)

    if not fieldnames:
        yield ""
        return

    # Write header row
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    yield output.getvalue()

    # Write data rows in chunks for efficiency
    chunk_size = 200
    for i in range(0, len(records), chunk_size):
        chunk_output = io.StringIO()
        chunk_writer = csv.DictWriter(chunk_output, fieldnames=fieldnames, extrasaction="ignore")
        for rec in records[i:i + chunk_size]:
            row = rec.data if isinstance(rec.data, dict) else {}
            sanitized_row = {
                k: sanitize_csv_value(json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                for k, v in row.items()
            }
            chunk_writer.writerow(sanitized_row)
        yield chunk_output.getvalue()


def _generate_json(records) -> Generator[str, None, None]:
    """
    Generator that yields JSON content in a streaming-friendly way.
    Outputs a well-formed JSON array.
    """
    if not records:
        yield "[]"
        return

    yield "[\n"
    for i, rec in enumerate(records):
        data = rec.data if isinstance(rec.data, dict) else {}
        line = json.dumps(data, ensure_ascii=False)
        if i < len(records) - 1:
            yield f"  {line},\n"
        else:
            yield f"  {line}\n"
    yield "]\n"


@router.get("/csv", summary="Export Job Results as CSV")
def export_csv(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Export all scraped records for a specific job as a downloadable CSV file.

    - Returns an empty CSV body if no records exist.
    - Streams rows for memory efficiency with large datasets.
    - Applies CSV Injection formula protection.
    - Content-Type: text/csv
    """
    verify_job_ownership(job_id, current_user.id, db)

    records = get_all_records_by_job(db, job_id=job_id)

    filename = f"scrapehub_job_{job_id}_results.csv"
    headers = {
        "Content-Disposition": f'attachment; filename="{filename}"'
    }

    return StreamingResponse(
        _generate_csv(records),
        media_type="text/csv; charset=utf-8",
        headers=headers
    )


@router.get("/json", summary="Export Job Results as JSON")
def export_json(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Export all scraped records for a specific job as a downloadable JSON file.

    - Returns an empty JSON array `[]` if no records exist.
    - Streams records for memory efficiency with large datasets.
    - Content-Type: application/json
    """
    verify_job_ownership(job_id, current_user.id, db)

    records = get_all_records_by_job(db, job_id=job_id)

    filename = f"scrapehub_job_{job_id}_results.json"
    headers = {
        "Content-Disposition": f'attachment; filename="{filename}"'
    }

    return StreamingResponse(
        _generate_json(records),
        media_type="application/json; charset=utf-8",
        headers=headers
    )
