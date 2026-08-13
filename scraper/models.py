from typing import Optional, Dict, List, Any, Union
from pydantic import BaseModel, HttpUrl, Field

class FieldConfig(BaseModel):
    name: str
    selector: str
    attribute: str = "text"  # "text", "href", "src", "title", "alt", etc.

class ScraperConfig(BaseModel):
    url: str
    fields: Union[Dict[str, str], List[FieldConfig]]
    container_selector: Optional[str] = None  # CSS selector for items list e.g. ".product-card"
    pagination_selector: Optional[str] = None  # CSS selector for "Next Page" link e.g. "a.next"
    max_pages: int = Field(default=1, ge=1, le=50)
    delay: float = Field(default=1.0, ge=0.0, le=10.0)
    timeout: int = Field(default=15, ge=1, le=60)
    user_agent: str = Field(
        default="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) ScrapeHub/1.0 Chrome/125.0.0.0 Safari/537.36"
    )

    def normalized_fields(self) -> List[FieldConfig]:
        """Convert fields dictionary or list into a standardized List[FieldConfig]."""
        if isinstance(self.fields, dict):
            return [
                FieldConfig(name=k, selector=v, attribute="text")
                for k, v in self.fields.items()
            ]
        return self.fields

class ScraperResult(BaseModel):
    success: bool
    url: str
    records: List[Dict[str, Any]]
    total_records: int
    pages_scraped: int
    error: Optional[str] = None
