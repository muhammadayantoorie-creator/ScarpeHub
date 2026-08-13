import pytest
import json
import csv
import io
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
def export_env():
    """
    Set up a complete test environment with:
    - User A (owner) with a completed job and records
    - User A with an empty job (no records)
    - User B (non-owner) for authorization tests
    """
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
        # ── Register User A ──
        client.post("/api/auth/register", json={
            "name": "Export User A",
            "email": "export_a@example.com",
            "password": "Password123"
        })
        token_a = client.post("/api/auth/login", json={
            "email": "export_a@example.com",
            "password": "Password123"
        }).json()["access_token"]
        headers_a = {"Authorization": f"Bearer {token_a}"}

        # ── Register User B ──
        client.post("/api/auth/register", json={
            "name": "Export User B",
            "email": "export_b@example.com",
            "password": "Password123"
        })
        token_b = client.post("/api/auth/login", json={
            "email": "export_b@example.com",
            "password": "Password123"
        }).json()["access_token"]
        headers_b = {"Authorization": f"Bearer {token_b}"}

        # ── Job WITH records (User A) ──
        create_res = client.post("/api/jobs", headers=headers_a, json={
            "url": "https://example.com/products",
            "fields": {"title": "h1"}
        })
        job_with_data = create_res.json()["id"]

        db = TestingSessionLocal()
        update_job_status(db, job_id=job_with_data, status=JobStatus.COMPLETED, total_records=3)
        bulk_create_records(db, job_id=job_with_data, records_data=[
            {"title": "Widget Alpha", "price": "$10.00", "category": "Tools"},
            {"title": "=1+2", "price": "+CMD('calc')", "category": "@danger"},
            {"title": "Widget Gamma", "price": "$7.99",  "category": "Tools"},
        ])
        db.close()

        # ── Job WITHOUT records (User A) ──
        empty_res = client.post("/api/jobs", headers=headers_a, json={
            "url": "https://example.com/empty",
            "fields": {"title": "h1"}
        })
        job_empty = empty_res.json()["id"]

        yield {
            "client": client,
            "headers_a": headers_a,
            "headers_b": headers_b,
            "job_with_data": job_with_data,
            "job_empty": job_empty,
        }

    app.dependency_overrides.clear()


# ─────────────────────────────────────────────────────────────
#  CSV Export Tests
# ─────────────────────────────────────────────────────────────

def test_export_csv_content_type(export_env):
    """CSV export should return text/csv content type."""
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_with_data']}/export/csv",
        headers=export_env["headers_a"]
    )
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]


def test_export_csv_filename(export_env):
    """CSV export should include a proper Content-Disposition filename."""
    job_id = export_env["job_with_data"]
    res = export_env["client"].get(
        f"/api/jobs/{job_id}/export/csv",
        headers=export_env["headers_a"]
    )
    assert res.status_code == 200
    disposition = res.headers.get("content-disposition", "")
    assert f"scrapehub_job_{job_id}_results.csv" in disposition
    assert "attachment" in disposition


def test_export_csv_formula_injection_sanitization(export_env):
    """CSV export should prepend a single quote to formula trigger characters (=, +, -, @)."""
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_with_data']}/export/csv",
        headers=export_env["headers_a"]
    )
    assert res.status_code == 200

    reader = csv.DictReader(io.StringIO(res.text))
    rows = list(reader)

    # Search for sanitized row
    sanitized_title = [r["title"] for r in rows if "'=1+2" in r["title"]]
    sanitized_price = [r["price"] for r in rows if "'+CMD('calc')" in r["price"]]
    sanitized_cat = [r["category"] for r in rows if "'@danger" in r["category"]]

    assert len(sanitized_title) == 1
    assert len(sanitized_price) == 1
    assert len(sanitized_cat) == 1


def test_export_csv_empty_dataset(export_env):
    """CSV export with no records should return 200 with an empty body."""
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_empty']}/export/csv",
        headers=export_env["headers_a"]
    )
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert res.text.strip() == ""


# ─────────────────────────────────────────────────────────────
#  JSON Export Tests
# ─────────────────────────────────────────────────────────────

def test_export_json_content_type(export_env):
    """JSON export should return application/json content type."""
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_with_data']}/export/json",
        headers=export_env["headers_a"]
    )
    assert res.status_code == 200
    assert "application/json" in res.headers["content-type"]


def test_export_json_filename(export_env):
    """JSON export should include a proper Content-Disposition filename."""
    job_id = export_env["job_with_data"]
    res = export_env["client"].get(
        f"/api/jobs/{job_id}/export/json",
        headers=export_env["headers_a"]
    )
    assert res.status_code == 200
    disposition = res.headers.get("content-disposition", "")
    assert f"scrapehub_job_{job_id}_results.json" in disposition
    assert "attachment" in disposition


def test_export_json_data_correctness(export_env):
    """JSON export should return a valid JSON array with correct record data."""
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_with_data']}/export/json",
        headers=export_env["headers_a"]
    )
    assert res.status_code == 200

    data = json.loads(res.text)
    assert isinstance(data, list)
    assert len(data) == 3

    for record in data:
        assert "title" in record
        assert "price" in record
        assert "category" in record


def test_export_json_empty_dataset(export_env):
    """JSON export with no records should return an empty JSON array []."""
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_empty']}/export/json",
        headers=export_env["headers_a"]
    )
    assert res.status_code == 200
    assert "application/json" in res.headers["content-type"]
    data = json.loads(res.text)
    assert isinstance(data, list)
    assert len(data) == 0


# ─────────────────────────────────────────────────────────────
#  Authorization Tests
# ─────────────────────────────────────────────────────────────

def test_export_csv_unauthorized_user(export_env):
    """User B should not be able to export User A's job as CSV (403)."""
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_with_data']}/export/csv",
        headers=export_env["headers_b"]
    )
    assert res.status_code == 403


def test_export_json_unauthorized_user(export_env):
    """User B should not be able to export User A's job as JSON (403)."""
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_with_data']}/export/json",
        headers=export_env["headers_b"]
    )
    assert res.status_code == 403


def test_export_csv_no_auth(export_env):
    """Export without auth token should return 401."""
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_with_data']}/export/csv"
    )
    assert res.status_code == 401


def test_export_json_no_auth(export_env):
    """Export without auth token should return 401."""
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_with_data']}/export/json"
    )
    assert res.status_code == 401


def test_export_csv_query_token(export_env):
    """Export CSV using token query parameter should return 200 OK."""
    token = export_env["headers_a"]["Authorization"].split()[1]
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_with_data']}/export/csv?token={token}"
    )
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    disposition = res.headers.get("content-disposition", "")
    assert f"scrapehub_job_{export_env['job_with_data']}_results.csv" in disposition


def test_export_json_query_token(export_env):
    """Export JSON using token query parameter should return 200 OK."""
    token = export_env["headers_a"]["Authorization"].split()[1]
    res = export_env["client"].get(
        f"/api/jobs/{export_env['job_with_data']}/export/json?token={token}"
    )
    assert res.status_code == 200
    assert "application/json" in res.headers["content-type"]
    data = json.loads(res.text)
    assert isinstance(data, list)
    assert len(data) == 3


def test_export_csv_nonexistent_job(export_env):
    """Export CSV for a non-existent job should return 404."""
    res = export_env["client"].get(
        "/api/jobs/99999/export/csv",
        headers=export_env["headers_a"]
    )
    assert res.status_code == 404


def test_export_json_nonexistent_job(export_env):
    """Export JSON for a non-existent job should return 404."""
    res = export_env["client"].get(
        "/api/jobs/99999/export/json",
        headers=export_env["headers_a"]
    )
    assert res.status_code == 404
