import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app.parser import parse_pdf
from app.utils import compute_sha256

# Setup a local test database file
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    # Make sure PDFs exist before running tests
    if not os.path.exists("data/ct200_manual.pdf") or not os.path.exists("data/ct200_manual_v2.pdf"):
        import subprocess
        subprocess.run(["python", "create_sample_pdfs.py"], check=True)

    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    # clean up test db file after test suite runs
    if os.path.exists("test.db"):
        try:
            os.remove("test.db")
        except Exception:
            pass

# Test 1: Parser creates parent child hierarchy
def test_parser_hierarchy():
    nodes = parse_pdf("data/ct200_manual.pdf", "v1")
    assert len(nodes) > 0

    # Check parent-child mapping: "2.1 Warnings" should have parent "v1_2"
    warnings_node = next((n for n in nodes if n["id"] == "v1_2.1"), None)
    assert warnings_node is not None, "v1_2.1 Warnings node should exist"
    assert warnings_node["parent_id"] == "v1_2", "v1_2.1 should have parent v1_2"

    # "2 Safety" should have no parent (parent_id is None)
    safety_node = next((n for n in nodes if n["id"] == "v1_2"), None)
    assert safety_node is not None, "v1_2 Safety node should exist"
    assert safety_node["parent_id"] is None, "v1_2 should have no parent"

# Test 2: Hash changes when body changes
def test_hash_changes_on_body_change():
    body_text_v1 = "WARNING: Do not exceed the maximum input voltage of 240V AC."
    body_text_v2 = "WARNING: Do not exceed the maximum input voltage of 220V AC."

    hash1 = compute_sha256(body_text_v1)
    hash2 = compute_sha256(body_text_v2)

    assert hash1 != hash2, "Content hashes must be different for different bodies"

# Test 3: Search API returns matching node
def test_search_api():
    client = TestClient(app)

    # Ingest document first via API
    ingest_resp = client.post("/ingest?filepath=data/ct200_manual.pdf&version=v1&is_latest=true")
    assert ingest_resp.status_code == 201, "Ingest should succeed"

    # Search for "Warnings"
    search_resp = client.get("/search?q=Warnings")
    assert search_resp.status_code == 200

    results = search_resp.json()
    assert len(results) > 0, "Should return at least one result"

    # Verify that the Warnings node v1_2.1 is present in the search results
    has_warnings = any(node["id"] == "v1_2.1" for node in results)
    assert has_warnings, "Search results should contain node v1_2.1"
