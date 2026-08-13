import sys
import os
import logging
from typing import Dict, Any

# Ensure project root is in python path so scraper module can be imported cleanly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from app.core.database import SessionLocal
from app.crud.job import update_job_status, get_job_by_id
from app.crud.record import bulk_create_records
from app.models.job import JobStatus
from scraper.engine import ScrapeHubEngine
from scraper.models import ScraperConfig

logger = logging.getLogger("scrapehub.jobs")

def run_scraping_job_background(job_id: int, config_dict: Dict[str, Any]):
    """
    Background worker function executed asynchronously by FastAPI BackgroundTasks.
    Runs the scraper engine, updates job status, and persists scraped records into the database.
    """
    db = SessionLocal()
    try:
        logger.info(f"Starting background scraping job #{job_id}")
        
        # 1. Update job status to RUNNING
        update_job_status(db, job_id=job_id, status=JobStatus.RUNNING)

        # 2. Build ScraperConfig and instantiate ScrapeHubEngine
        scraper_config = ScraperConfig(**config_dict)
        engine = ScrapeHubEngine()

        # 3. Execute scraping
        result = engine.scrape(scraper_config)

        # 4. Process result
        if result.success and not result.error:
            if result.records:
                bulk_create_records(db, job_id=job_id, records_data=result.records)
            
            update_job_status(
                db,
                job_id=job_id,
                status=JobStatus.COMPLETED,
                total_records=result.total_records
            )
            logger.info(f"Job #{job_id} completed successfully with {result.total_records} records.")
        else:
            error_msg = result.error or "Scraping completed with zero records or failed to extract target elements."
            if result.records:
                bulk_create_records(db, job_id=job_id, records_data=result.records)
            
            update_job_status(
                db,
                job_id=job_id,
                status=JobStatus.FAILED,
                error_message=error_msg,
                total_records=result.total_records
            )
            logger.warning(f"Job #{job_id} failed: {error_msg}")

    except Exception as e:
        logger.exception(f"Unhandled exception during background execution of job #{job_id}: {e}")
        update_job_status(
            db,
            job_id=job_id,
            status=JobStatus.FAILED,
            error_message=f"System error: {str(e)}"
        )
    finally:
        db.close()
