import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend")))

from app.core.database import Base
from app.models.job import JobStatus
from app.crud.user import (
    create_user,
    get_user_by_id,
    get_user_by_email,
    get_users,
    delete_user
)
from app.crud.job import (
    create_job,
    get_job_by_id,
    get_jobs_by_user,
    update_job_status,
    get_job_statistics,
    delete_job
)
from app.crud.record import (
    create_record,
    bulk_create_records,
    get_record_by_id,
    get_records_by_job,
    delete_record
)

# Use in-memory SQLite database for isolated test execution
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture
def db_session():
    engine = create_engine(
        SQLALCHEMY_TEST_DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()

def test_user_crud(db_session):
    # 1. Create user
    user = create_user(db_session, name="Test User", email="test@example.com", password_hash="hashed_pw_123")
    assert user.id is not None
    assert user.name == "Test User"
    assert user.email == "test@example.com"

    # 2. Get user by ID and email
    fetched_by_id = get_user_by_id(db_session, user.id)
    assert fetched_by_id is not None
    assert fetched_by_id.email == "test@example.com"

    fetched_by_email = get_user_by_email(db_session, "TEST@example.com") # case insensitivity check
    assert fetched_by_email is not None
    assert fetched_by_email.id == user.id

    # 3. List users
    users = get_users(db_session)
    assert len(users) == 1

    # 4. Delete user
    assert delete_user(db_session, user.id) is True
    assert get_user_by_id(db_session, user.id) is None

def test_job_crud(db_session):
    user = create_user(db_session, name="Job Owner", email="job@example.com", password_hash="pw_hash")
    
    # 1. Create job
    job = create_job(db_session, user_id=user.id, url="https://example.com/products")
    assert job.id is not None
    assert job.status == JobStatus.PENDING
    assert job.total_records == 0

    # 2. Update job status to RUNNING then COMPLETED
    updated_running = update_job_status(db_session, job.id, JobStatus.RUNNING)
    assert updated_running.status == JobStatus.RUNNING
    assert updated_running.started_at is not None

    updated_completed = update_job_status(
        db_session, 
        job.id, 
        JobStatus.COMPLETED, 
        total_records=25
    )
    assert updated_completed.status == JobStatus.COMPLETED
    assert updated_completed.total_records == 25
    assert updated_completed.completed_at is not None

    # 3. Get job statistics
    stats = get_job_statistics(db_session, user_id=user.id)
    assert stats.total_jobs == 1
    assert stats.successful_jobs == 1
    assert stats.total_records_scraped == 25

def test_record_crud(db_session):
    user = create_user(db_session, name="Data User", email="data@example.com", password_hash="pw")
    job = create_job(db_session, user_id=user.id, url="https://quotes.toscrape.com")
    
    # 1. Bulk insert records
    sample_records = [
        {"title": "Quote 1", "author": "Albert Einstein", "price": "$10"},
        {"title": "Quote 2", "author": "J.K. Rowling", "price": "$15"},
        {"title": "Quote 3", "author": "Jane Austen", "price": "$20"},
    ]
    created = bulk_create_records(db_session, job_id=job.id, records_data=sample_records)
    assert len(created) == 3

    # 2. Query records by job
    records, total = get_records_by_job(db_session, job_id=job.id)
    assert total == 3
    assert len(records) == 3

    # 3. Search filter
    filtered_records, total_filtered = get_records_by_job(db_session, job_id=job.id, search="Einstein")
    assert total_filtered == 1
    assert filtered_records[0].data["author"] == "Albert Einstein"

    # 4. Delete single record
    record_id_to_delete = created[0].id
    assert delete_record(db_session, record_id_to_delete) is True
    _, new_total = get_records_by_job(db_session, job_id=job.id)
    assert new_total == 2

def test_cascade_deletion(db_session):
    user = create_user(db_session, name="Cascade User", email="cascade@example.com", password_hash="pw")
    job = create_job(db_session, user_id=user.id, url="https://example.com")
    create_record(db_session, job_id=job.id, data={"key": "val"})

    # Deleting user should cascade delete job and record
    delete_user(db_session, user.id)
    assert get_job_by_id(db_session, job.id) is None
    records, total = get_records_by_job(db_session, job_id=job.id)
    assert total == 0
