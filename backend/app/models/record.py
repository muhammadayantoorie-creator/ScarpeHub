from datetime import datetime, timezone
from sqlalchemy import Column, Integer, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from app.core.database import Base

def utc_now():
    return datetime.now(timezone.utc)

class ScrapedRecord(Base):
    __tablename__ = "scraped_records"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("scraping_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    data = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    job = relationship("ScrapingJob", back_populates="records")
