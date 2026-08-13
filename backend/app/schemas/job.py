from datetime import datetime
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, ConfigDict
from app.models.job import JobStatus

class FieldSelector(BaseModel):
    name: str
    selector: str
    attribute: Optional[str] = "text"  # "text", "href", "src", "title", etc.

class JobCreate(BaseModel):
    url: str
    fields: Union[Dict[str, str], List[FieldSelector]]
    container_selector: Optional[str] = None
    pagination_selector: Optional[str] = None
    max_pages: Optional[int] = 1
    delay: Optional[float] = 1.0

class JobResponse(BaseModel):
    id: int
    user_id: int
    url: str
    status: JobStatus
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    total_records: int
    error_message: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class JobStatistics(BaseModel):
    total_jobs: int
    successful_jobs: int
    failed_jobs: int
    running_jobs: int
    pending_jobs: int
    total_records_scraped: int
