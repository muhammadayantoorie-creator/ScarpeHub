from datetime import datetime
from typing import Dict, Any, List
from pydantic import BaseModel, ConfigDict, Field

class RecordResponse(BaseModel):
    id: int
    job_id: int
    data: Dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class PaginatedResultsResponse(BaseModel):
    job_id: int
    total: int
    page: int
    page_size: int
    total_pages: int
    results: List[RecordResponse]
