import pytest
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
from app.crud.job import create_job

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture
def results_setup():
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
        client.post("/api/auth/register", json={"name": "Owner A", "email": "ownera@example.com", "password": "Password123"})
        token_a = client.post("/api/auth/login", json={"email": "ownera@example.com", "password": "Password123"}).json()["access_token"]
        
        # Register User B
        client.post("/api/auth/register", json={"name": "Owner B", "email": "ownerb@example.com", "password": "Password123"})
        token_b = client.post("/api/auth/login", json={"email": "ownerb@example.com", "password": "Password123"}).json()["access_token"]

        # Create Job & 5 Records for User A
        headers_a = {"Authorization": f"Bearer {token_a}"}
        create_res = client.post("/api/jobs", headers=headers_a, json={"url": "https://example.com/tech", "fields": {"title": "h1"}})
        job_id_a = create_res.json()["id"]

        db = TestingSessionLocal()
        records_payload = [
            {"title": "Laptop Pro 15", "category": "Electronics", "price": "$1200"},
            {"title": "Wireless Mouse", "category": "Accessories", "price": "$25"},
            {"title": "Mechanical Keyboard", "category": "Accessories", "price": "$90"},
            {"title": "Gaming Monitor 27", "category": "Electronics", "price": "$350"},
            {"title": "USB-C Hub", "category": "Accessories", "price": "$40"},
        ]
        bulk_create_records(db, job_id=job_id_a, records_data=records_payload)
        db.close()

        yield {
            "client": client,
            "headers_a": headers_a,
            "headers_b": {"Authorization": f"Bearer {token_b}"},
            "job_id_a": job_id_a,
        }

    app.dependency_overrides.clear()

def test_get_paginated_results(results_setup):
    client = results_setup["client"]
    headers_a = results_setup["headers_a"]
    job_id = results_setup["job_id_a"]

    # Request Page 1 with page_size=2
    res = client.get(f"/api/jobs/{job_id}/results?page=1&page_size=2", headers=headers_a)
    assert res.status_code == 200
    data = res.json()
    assert data["job_id"] == job_id
    assert data["total"] == 5
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert data["total_pages"] == 3
    assert len(data["results"]) == 2

def test_search_results(results_setup):
    client = results_setup["client"]
    headers_a = results_setup["headers_a"]
    job_id = results_setup["job_id_a"]

    # Search for "Laptop"
    res = client.get(f"/api/jobs/{job_id}/results?search=Laptop", headers=headers_a)
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert data["results"][0]["data"]["title"] == "Laptop Pro 15"

def test_sort_results(results_setup):
    client = results_setup["client"]
    headers_a = results_setup["headers_a"]
    job_id = results_setup["job_id_a"]

    # Sort descending by id
    res = client.get(f"/api/jobs/{job_id}/results?sort_by=id&order=desc", headers=headers_a)
    assert res.status_code == 200
    results = res.json()["results"]
    assert results[0]["id"] > results[1]["id"]

def test_get_and_delete_single_record(results_setup):
    client = results_setup["client"]
    headers_a = results_setup["headers_a"]
    job_id = results_setup["job_id_a"]

    # Get first page results to find a record ID
    page_res = client.get(f"/api/jobs/{job_id}/results", headers=headers_a)
    record_id = page_res.json()["results"][0]["id"]

    # Get single record
    rec_res = client.get(f"/api/jobs/{job_id}/results/{record_id}", headers=headers_a)
    assert rec_res.status_code == 200
    assert rec_res.json()["id"] == record_id

    # Delete record
    del_res = client.delete(f"/api/jobs/{job_id}/results/{record_id}", headers=headers_a)
    assert del_res.status_code == 200

    # Confirm 404 after deletion
    rec_res_after = client.get(f"/api/jobs/{job_id}/results/{record_id}", headers=headers_a)
    assert rec_res_after.status_code == 404

def test_results_user_isolation(results_setup):
    client = results_setup["client"]
    headers_b = results_setup["headers_b"]
    job_id = results_setup["job_id_a"]

    # User B tries to view User A's results -> 403 Forbidden
    res_b = client.get(f"/api/jobs/{job_id}/results", headers=headers_b)
    assert res_b.status_code == 403
