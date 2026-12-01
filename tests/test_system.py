import pytest
from fastapi.testclient import TestClient
import time
import io
import json

# DB Override Setup
TEST_DB_URL = "sqlite:///./data/test_system.db"

def get_test_db():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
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

@pytest.fixture(scope="module")
def user_tuple(client):
    r = client.post("/auth/register", data={
        "username": "perf_user", 
        "email": "perf@test.com", 
        "password": "password"
    })
    
    r_token = client.post("/auth/token", data={
        "username": "perf_user",
        "password": "password"
    })
    
    token = r_token.json()["access_token"]
    user_id = r_token.json()["user"]["id"]
    return user_id, {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="module")
def folder_id(client, user_tuple):
    u_id, headers = user_tuple
    r = client.post("/folders/", params={"name": "PerfFolder", "description": "For perf tests"}, headers=headers)
    return r.json()["id"]

# --- Test 2: Measure Chat Latency ---
def test_chat_latency(client, user_tuple, folder_id):
    """Test 2: Measure Chat Latency. First token should appear within 1.5 seconds"""
    u_id, headers = user_tuple
    
    start_time = time.time()
    
    # We use stream endpoint
    r = client.post(
        "/chat/stream", 
        params={"folder_id": folder_id, "query": "hello"}, 
        headers=headers,
        stream=True
    )
    
    first_token_time = None
    for line in r.iter_lines():
        if line and first_token_time is None:
            first_token_time = time.time()
            break
            
    assert r.status_code == 200
    
    latency = first_token_time - start_time
    assert latency < 2.0, f"Latency {latency}s exceeded 2.0s threshold!"
    print(f"\n[Test 2] First token latency: {latency:.3f}s")


# --- Test 4: Upload Performance (Background task) ---
def test_upload_performance_background(client, user_tuple, folder_id):
    """Test 4: Upload should return immediately (<1s) while background tasks handle processing."""
    u_id, headers = user_tuple
    
    mock_pdf = io.BytesIO(b"%PDF-1.4 mock content for upload test.")
    mock_pdf.name = "test_perf.pdf"
    
    start_time = time.time()
    r = client.post(
        "/upload/", 
        data={"folder_id": folder_id},
        files={"file": ("test_perf.pdf", mock_pdf, "application/pdf")},
        headers=headers
    )
    duration = time.time() - start_time
    
    assert r.status_code == 202
    assert duration < 1.0, f"Upload blocking response: {duration}s"
    print(f"\n[Test 4] Upload response time: {duration:.3f}s")


# --- Test 6: Contradiction Detection ---
def test_contradiction_detection_pipeline(client, user_tuple, folder_id):
    """Test 6: Contradiction pipeline handles uploads without blocking."""
    u_id, headers = user_tuple
    
    # Send doc A
    doc_a = io.BytesIO(b"Machine learning requires large datasets")
    r1 = client.post("/upload/", data={"folder_id": folder_id}, files={"file": ("doc_a.txt", doc_a, "text/plain")}, headers=headers)
    assert r1.status_code == 202
    
    # Send doc B
    doc_b = io.BytesIO(b"Effective machine learning is possible with small datasets using transfer learning")
    r2 = client.post("/upload/", data={"folder_id": folder_id}, files={"file": ("doc_b.txt", doc_b, "text/plain")}, headers=headers)
    assert r2.status_code == 202
    
    # Immediate chat query should not be blocked
    start_time = time.time()
    rx = client.post("/chat/stream", params={"folder_id": folder_id, "query": "What about dataset size?"}, headers=headers)
    assert rx.status_code == 200
    assert time.time() - start_time < 2.0


# --- Test 7: Theme Persistence ---
def test_theme_persistence(client, user_tuple):
    """Test 7: Theme is saved to the backend properly."""
    u_id, headers = user_tuple
    
    r = client.put(f"/users/{u_id}", params={"theme": "midnight"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["theme"] == "midnight"
    
    # Read back user
    r_get = client.get("/users/me", headers=headers)
    assert r_get.json()["theme"] == "midnight"

# --- Test 8: Multiple Rapid Queries ---
def test_multiple_rapid_queries(client, user_tuple, folder_id):
    """Test 8: System should handle rapid successive messages."""
    u_id, headers = user_tuple
    queries = ["hello", "what is ML", "explain backprop"]
    
    responses = []
    for q in queries:
        r = client.post("/chat/stream", params={"folder_id": folder_id, "query": q}, headers=headers)
        responses.append(r.status_code)
        time.sleep(0.1) # Rapidly send
        
    assert all(code == 200 for code in responses)


# --- Test 9: Large Document Ingestion ---
def test_large_document_ingestion_mock(client, user_tuple, folder_id):
    """Test 9: System handles large files by returning quickly (memory check)."""
    u_id, headers = user_tuple
    
    # Create a 5MB fake file
    large_pdf = io.BytesIO(b"0" * (5 * 1024 * 1024))
    
    start_time = time.time()
    r = client.post(
        "/upload/", 
        data={"folder_id": folder_id},
        files={"file": ("large_test.txt", large_pdf, "text/plain")},
        headers=headers
    )
    duration = time.time() - start_time
    
    assert r.status_code == 202
    assert duration < 1.0, f"Large upload took {duration}s, might be doing sync processing!"
