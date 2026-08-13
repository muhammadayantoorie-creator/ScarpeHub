import pytest
import json
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend")))

from app.main import app
from app.core.database import Base, get_db
from app.crud.record import bulk_create_records
from app.crud.job import update_job_status
from app.models.job import JobStatus

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture
def export_setup():
    engine = create_engine(
        SQLALCHEMY_TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        # Register User A
        client.post("/api/auth/register", json={"name": "Analytics User", "email": "analytics@example.com", "password": "Password123"})
        token_a = client.post("/api/auth/login", json={"email": "analytics@example.com", "password": "Password123"}).json()["access_token"]
        headers_a = {"Authorization": f"Bearer {token_a}"}

        # Create Job & Insert Records
        create_res = client.post("/api/jobs", headers=headers_a, json={"url": "https://example.com/books", "fields": {"title": "h1"}})
        job_id = create_res.json()["id"]

        db = TestingSessionLocal()
        update_job_status(db, job_id=job_id, status=JobStatus.COMPLETED, total_records=2)
        records_payload = [
            {"title": "Python 101", "price": "$30"},
            {"title": "FastAPI Guide", "price": "$45"}
        ]
        bulk_create_records(db, job_id=job_id, records_data=records_payload)
        db.close()

        yield {
            "client": client,
            "headers": headers_a,
            "job_id": job_id
        }

    app.dependency_overrides.clear()

def test_export_csv(export_setup):
    client = export_setup["client"]
    headers = export_setup["headers"]
    job_id = export_setup["job_id"]

    res = client.get(f"/api/jobs/{job_id}/export/csv", headers=headers)
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert "Python 101" in res.text
    assert "FastAPI Guide" in res.text

def test_export_json(export_setup):
    client = export_setup["client"]
    headers = export_setup["headers"]
    job_id = export_setup["job_id"]

    res = client.get(f"/api/jobs/{job_id}/export/json", headers=headers)
    assert res.status_code == 200
    assert "application/json" in res.headers["content-type"]
    data = json.loads(res.text)
    assert len(data) == 2
    assert data[0]["title"] == "Python 101"

def test_dashboard_analytics(export_setup):
    client = export_setup["client"]
    headers = export_setup["headers"]

    res = client.get("/api/analytics/dashboard", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["total_jobs"] == 1
    assert data["successful_jobs"] == 1
    assert data["total_records_scraped"] == 2
    assert len(data["recent_jobs"]) == 1

def test_job_analytics(export_setup):
    client = export_setup["client"]
    headers = export_setup["headers"]
    job_id = export_setup["job_id"]

    res = client.get(f"/api/analytics/jobs/{job_id}", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["job_id"] == job_id
    assert data["status"] == "completed"
    assert data["total_records"] == 2
