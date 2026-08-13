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

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture
def client():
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
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

def test_successful_registration(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Jane Doe",
            "email": "jane@example.com",
            "password": "SecurePassword123!"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Jane Doe"
    assert data["email"] == "jane@example.com"
    assert "id" in data
    assert "password_hash" not in data

def test_duplicate_registration(client):
    user_payload = {
        "name": "John Smith",
        "email": "john@example.com",
        "password": "Password123!"
    }
    # First registration
    res1 = client.post("/api/auth/register", json=user_payload)
    assert res1.status_code == 201

    # Duplicate registration attempt
    res2 = client.post("/api/auth/register", json=user_payload)
    assert res2.status_code == 400
    res_data = res2.json()
    error_msg = res_data.get("error") or res_data.get("detail", "")
    assert "already exists" in error_msg

def test_successful_login(client):
    # Register user first
    client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": "alice@example.com", "password": "MySecretPassword"}
    )

    # Login attempt
    response = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "MySecretPassword"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "alice@example.com"

def test_incorrect_password(client):
    client.post(
        "/api/auth/register",
        json={"name": "Bob", "email": "bob@example.com", "password": "CorrectPassword"}
    )

    # Login with wrong password
    response = client.post(
        "/api/auth/login",
        json={"email": "bob@example.com", "password": "WrongPassword"}
    )
    assert response.status_code == 401
    res_data = response.json()
    error_msg = res_data.get("error") or res_data.get("detail", "")
    assert "Incorrect email or password" in error_msg

def test_protected_endpoint_without_token(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401

def test_protected_endpoint_with_valid_token(client):
    # Register & Login
    client.post(
        "/api/auth/register",
        json={"name": "Charlie", "email": "charlie@example.com", "password": "CharliePassword"}
    )
    login_res = client.post(
        "/api/auth/login",
        json={"email": "charlie@example.com", "password": "CharliePassword"}
    )
    token = login_res.json()["access_token"]

    # Access protected /api/auth/me with Bearer token
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Charlie"
    assert data["email"] == "charlie@example.com"
