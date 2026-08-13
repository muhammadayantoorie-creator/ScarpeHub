"""
Standalone database initialization script for ScrapeHub.
Creates all database tables and verifies schema connectivity.
"""
import sys
import os

# Add backend to Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.core.database import init_db, engine, Base
from app.models import User, ScrapingJob, ScrapedRecord

def main():
    print("Initializing ScrapeHub Database...")
    try:
        init_db()
        print("Successfully created tables:")
        for table_name in Base.metadata.tables.keys():
            print(f" - {table_name}")
        print("Database structure successfully initialized!")
    except Exception as e:
        print(f"Database initialization failed: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
