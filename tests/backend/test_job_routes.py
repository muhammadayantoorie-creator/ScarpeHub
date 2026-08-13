import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend")))

from app.main import app
from app.core.database import Base, get_db
from app.services.job_service import run_scraping_job_background
from scraper.models import ScraperResult

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture
def test_setup():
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
    
    with patch("app.services.job_service.SessionLocal", TestingSessionLocal):
        with TestClient(app) as client:
            # Register User A
            client.post("/api/auth/register", json={"name": "User A", "email": "usera@example.com", "password": "Password123"})
            token_a = client.post("/api/auth/login", json={"email": "usera@example.com", "password": "Password123"}).json()["access_token"]
            
            # Register User B
            client.post("/api/auth/register", json={"name": "User B", "email": "userb@example.com", "password": "Password123"})
            token_b = client.post("/api/auth/login", json={"email": "userb@example.com", "password": "Password123"}).json()["access_token"]

            yield {
                "client": client,
                "headers_a": {"Authorization": f"Bearer {token_a}"},
                "headers_b": {"Authorization": f"Bearer {token_b}"},
            }

    app.dependency_overrides.clear()

def test_create_and_get_job(test_setup):
    client = test_setup["client"]
    headers_a = test_setup["headers_a"]

    # 1. Create job
    create_res = client.post(
        "/api/jobs",
        headers=headers_a,
        json={
            "url": "https://example.com/books",
            "fields": {"title": "h1", "price": ".price"}
        }
    )
    assert create_res.status_code == 201
    job_data = create_res.json()
    assert job_data["url"] == "https://example.com/books"
    assert job_data["status"] == "pending"
    job_id = job_data["id"]

    # 2. Get job details
    get_res = client.get(f"/api/jobs/{job_id}", headers=headers_a)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == job_id

    # 3. List jobs
    list_res = client.get("/api/jobs", headers=headers_a)
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

def test_user_isolation(test_setup):
    client = test_setup["client"]
    headers_a = test_setup["headers_a"]
    headers_b = test_setup["headers_b"]

    # User A creates a job
    create_res = client.post(
        "/api/jobs",
        headers=headers_a,
        json={"url": "https://example.com/private", "fields": {"title": "h1"}}
    )
    job_id = create_res.json()["id"]

    # User B attempts to view User A's job -> 403 Forbidden
    get_res_b = client.get(f"/api/jobs/{job_id}", headers=headers_b)
    assert get_res_b.status_code == 403

    # User B attempts to delete User A's job -> 403 Forbidden
    del_res_b = client.delete(f"/api/jobs/{job_id}", headers=headers_b)
    assert del_res_b.status_code == 403

def test_start_job_background(test_setup):
    client = test_setup["client"]
    headers_a = test_setup["headers_a"]

    # Create job
    create_res = client.post(
        "/api/jobs",
        headers=headers_a,
        json={"url": "https://example.com/items", "fields": {"title": "h2"}}
    )
    job_id = create_res.json()["id"]

    mock_result = ScraperResult(
        success=True,
        url="https://example.com/items",
        records=[
            {"title": "Item 1"},
            {"title": "Item 2"}
        ],
        total_records=2,
        pages_scraped=1
    )

    payload = {"url": "https://example.com/items", "fields": {"title": "h2"}}
    with patch("app.services.job_service.ScrapeHubEngine.scrape", return_value=mock_result):
        run_scraping_job_background(job_id, payload)

    get_res = client.get(f"/api/jobs/{job_id}", headers=headers_a)
    assert get_res.status_code == 200
    updated_job = get_res.json()
    assert updated_job["status"] == "completed"
    assert updated_job["total_records"] == 2

def test_failed_scraping_and_website_unavailable(test_setup):
    """Test job execution when target website returns an HTTP error or is unavailable."""
    client = test_setup["client"]
    headers_a = test_setup["headers_a"]

    create_res = client.post(
        "/api/jobs",
        headers=headers_a,
        json={"url": "https://example.com/404-page", "fields": {"title": "h1"}}
    )
    job_id = create_res.json()["id"]

    failed_result = ScraperResult(
        success=False,
        url="https://example.com/404-page",
        records=[],
        total_records=0,
        pages_scraped=0,
        error="HTTP 404 Not Found: Website unavailable"
    )

    payload = {"url": "https://example.com/404-page", "fields": {"title": "h1"}}
    with patch("app.services.job_service.ScrapeHubEngine.scrape", return_value=failed_result):
        run_scraping_job_background(job_id, payload)

    get_res = client.get(f"/api/jobs/{job_id}", headers=headers_a)
    assert get_res.status_code == 200
    job_data = get_res.json()
    assert job_data["status"] == "failed"
    assert "Website unavailable" in job_data["error_message"]

def test_empty_results_and_missing_selectors(test_setup):
    """Test scraping run where CSS selectors match no elements (0 records)."""
    client = test_setup["client"]
    headers_a = test_setup["headers_a"]

    create_res = client.post(
        "/api/jobs",
        headers=headers_a,
        json={"url": "https://example.com/empty-page", "fields": {"missing": ".nonexistent"}}
    )
    job_id = create_res.json()["id"]

    empty_result = ScraperResult(
        success=True,
        url="https://example.com/empty-page",
        records=[],
        total_records=0,
        pages_scraped=1
    )

    payload = {"url": "https://example.com/empty-page", "fields": {"missing": ".nonexistent"}}
    with patch("app.services.job_service.ScrapeHubEngine.scrape", return_value=empty_result):
        run_scraping_job_background(job_id, payload)

    get_res = client.get(f"/api/jobs/{job_id}", headers=headers_a)
    assert get_res.status_code == 200
    job_data = get_res.json()
    assert job_data["status"] == "completed"
    assert job_data["total_records"] == 0

def test_delete_job(test_setup):
    client = test_setup["client"]
    headers_a = test_setup["headers_a"]

    create_res = client.post(
        "/api/jobs",
        headers=headers_a,
        json={"url": "https://example.com/delete-me", "fields": {"title": "h1"}}
    )
    job_id = create_res.json()["id"]

    del_res = client.delete(f"/api/jobs/{job_id}", headers=headers_a)
    assert del_res.status_code == 200

    get_res = client.get(f"/api/jobs/{job_id}", headers=headers_a)
    assert get_res.status_code == 404
