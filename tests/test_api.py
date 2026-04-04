"""
Integration tests for the FastAPI router using an in-memory SQLite database.
Run: pytest tests/ -v
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# ─── DB Override Setup ────────────────────────────────────────────────────────

TEST_DB_URL = "sqlite:///./data/test_personal_kh.db"

test_engine = sessionmaker_test = None

def get_test_db():
    from app.database.session import Base
    engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture(scope="module")
def client():
    from main import app
    from app.database.session import get_db
    app.dependency_overrides[get_db] = get_test_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()

# ─── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def user_id(client):
    r = client.post("/users/", params={"username": "test_user", "email": "test@test.com"})
    assert r.status_code == 200
    return r.json()["id"]

@pytest.fixture(scope="module")
def folder_id(client, user_id):
    r = client.post("/folders/", params={"name": "Test Folder", "user_id": user_id})
    assert r.status_code == 200
    return r.json()["id"]

# ─── Tests ────────────────────────────────────────────────────────────────────

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}

def test_create_user(client):
    r = client.post("/users/", params={"username": "new_user", "email": "new@test.com"})
    assert r.status_code == 200
    data = r.json()
    assert data["username"] == "new_user"

def test_create_user_duplicate(client):
    client.post("/users/", params={"username": "dup_user", "email": "dup@test.com"})
    r = client.post("/users/", params={"username": "dup_user", "email": "dup2@test.com"})
    assert r.status_code == 409

def test_login_user(client, user_id):
    r = client.get("/users/login", params={"username": "test_user"})
    assert r.status_code == 200
    assert r.json()["id"] == user_id

def test_login_user_not_found(client):
    r = client.get("/users/login", params={"username": "ghost_user"})
    assert r.status_code == 404

def test_create_folder(client, user_id):
    r = client.post("/folders/", params={"name": "Bio Notes", "user_id": user_id})
    assert r.status_code == 200
    assert r.json()["name"] == "Bio Notes"

def test_list_folders(client, user_id, folder_id):
    r = client.get("/folders/", params={"user_id": user_id})
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    ids = [f["id"] for f in r.json()]
    assert folder_id in ids

def test_list_sessions_empty(client, user_id):
    r = client.get("/sessions/", params={"user_id": user_id})
    assert r.status_code == 200
    assert isinstance(r.json(), list)

def test_delete_folder(client, user_id):
    # Create a throwaway folder
    r = client.post("/folders/", params={"name": "Temp", "user_id": user_id})
    temp_id = r.json()["id"]
    r2 = client.delete(f"/folders/{temp_id}", params={"user_id": user_id})
    assert r2.status_code == 200
    # Verify it's gone
    r3 = client.get("/folders/", params={"user_id": user_id})
    ids = [f["id"] for f in r3.json()]
    assert temp_id not in ids

def test_upload_unsupported_format(client, user_id, folder_id):
    files = {"file": ("test.xyz", b"content", "application/octet-stream")}
    data  = {"user_id": user_id, "folder_id": folder_id}
    r = client.post("/upload/", files=files, data=data)
    assert r.status_code == 400

def test_session_messages_empty(client, folder_id):
    # Create a session manually — no such endpoint, so we test via chat
    pass
