from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import cast, String, asc, desc
from app.models.record import ScrapedRecord

def create_record(db: Session, job_id: int, data: dict) -> ScrapedRecord:
    """Create a single scraped record."""
    db_record = ScrapedRecord(
        job_id=job_id,
        data=data
    )
    db.add(db_record)
    db.commit()
    db.refresh(db_record)
    return db_record

def bulk_create_records(db: Session, job_id: int, records_data: List[dict]) -> List[ScrapedRecord]:
    """Bulk insert multiple scraped data records in a single transaction."""
    records = [
        ScrapedRecord(job_id=job_id, data=item)
        for item in records_data
    ]
    db.add_all(records)
    db.commit()
    for record in records:
        db.refresh(record)
    return records

def get_record_by_id(db: Session, record_id: int) -> Optional[ScrapedRecord]:
    """Retrieve a single scraped record by ID."""
    return db.query(ScrapedRecord).filter(ScrapedRecord.id == record_id).first()

def get_records_by_job(
    db: Session, 
    job_id: int, 
    page: int = 1, 
    page_size: int = 20,
    search: Optional[str] = None,
    sort_by: str = "id",
    order: str = "asc"
) -> Tuple[List[ScrapedRecord], int]:
    """
    Retrieve records belonging to a job with pagination, search, and sorting.
    Returns tuple of (records_list, total_count).
    """
    query = db.query(ScrapedRecord).filter(ScrapedRecord.job_id == job_id)
    
    if search and search.strip():
        search_pattern = f"%{search.strip().lower()}%"
        query = query.filter(cast(ScrapedRecord.data, String).ilike(search_pattern))

    total = query.count()

    # Determine sort column and direction
    sort_column = ScrapedRecord.id
    if sort_by == "created_at":
        sort_column = ScrapedRecord.created_at

    sort_func = desc if order.lower() == "desc" else asc
    query = query.order_by(sort_func(sort_column))

    # Apply pagination offset
    skip = (max(1, page) - 1) * page_size
    records = query.offset(skip).limit(page_size).all()

    return records, total

def delete_record(db: Session, record_id: int) -> bool:
    """Delete an individual scraped record by ID."""
    db_record = get_record_by_id(db, record_id)
    if db_record:
        db.delete(db_record)
        db.commit()
        return True
    return False

def delete_records_by_job(db: Session, job_id: int) -> int:
    """Delete all records associated with a specific job."""
    count = db.query(ScrapedRecord).filter(ScrapedRecord.job_id == job_id).delete(synchronize_session=False)
    db.commit()
    return count


def get_all_records_by_job(db: Session, job_id: int, batch_size: int = 500) -> List[ScrapedRecord]:
    """
    Retrieve ALL records for a job efficiently using batched loading.
    For large datasets this avoids a single massive query by paginating internally.
    Returns a flat list of all ScrapedRecord objects.
    """
    all_records: List[ScrapedRecord] = []
    offset = 0
    while True:
        batch = (
            db.query(ScrapedRecord)
            .filter(ScrapedRecord.job_id == job_id)
            .order_by(ScrapedRecord.id)
            .offset(offset)
            .limit(batch_size)
            .all()
        )
        if not batch:
            break
        all_records.extend(batch)
        offset += batch_size
    return all_records


def count_records_by_job(db: Session, job_id: int) -> int:
    """Return total record count for a specific job."""
    return db.query(ScrapedRecord).filter(ScrapedRecord.job_id == job_id).count()
