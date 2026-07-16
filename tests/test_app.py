import os
import sys
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app.parser import parse_pdf
from app.utils import compute_sha256

# Use in-memory SQLite for tests — always fresh, no file lock issues on Windows
SQLALCHEMY_DATABASE_URL = "sqlite://"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    # Keep the same connection alive so in-memory DB persists across requests
    poolclass=__import__("sqlalchemy.pool", fromlist=["StaticPool"]).StaticPool,
)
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
    """Ensure PDFs exist, create all tables, tear them down after tests."""
    # Auto-generate PDFs if missing
    if not os.path.exists("data/ct200_manual.pdf") or not os.path.exists("data/ct200_manual_v2.pdf"):
        import subprocess
        subprocess.run([sys.executable, "create_sample_pdfs.py"], check=True)

    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


# ─────────────────────────────────────────────
# Test 1: Parser creates parent-child hierarchy
# ─────────────────────────────────────────────
def test_parser_hierarchy():
    nodes = parse_pdf("data/ct200_manual.pdf", "v1")
    assert len(nodes) > 0, "Parser should extract at least one node"

    # "1.1 Intended Use" should have parent "v1_1" (Device Overview)
    node_1_1 = next((n for n in nodes if n["id"] == "v1_1.1"), None)
    assert node_1_1 is not None, "Node v1_1.1 (Intended Use) should exist"
    assert node_1_1["parent_id"] == "v1_1", "v1_1.1 should have parent v1_1"

    # "1. Device Overview" is top-level and should have no parent
    node_1 = next((n for n in nodes if n["id"] == "v1_1"), None)
    assert node_1 is not None, "Node v1_1 (Device Overview) should exist"
    assert node_1["parent_id"] is None, "v1_1 should have no parent"

    # "2.1 General Specifications" should have parent "v1_2"
    node_2_1 = next((n for n in nodes if n["id"] == "v1_2.1"), None)
    assert node_2_1 is not None, "Node v1_2.1 (General Specifications) should exist"
    assert node_2_1["parent_id"] == "v1_2", "v1_2.1 should have parent v1_2"


# ──────────────────────────────────────────────
# Test 2: Hash changes when body text changes
# ──────────────────────────────────────────────
def test_hash_changes_on_body_change():
    # V1: 250 measurement cycles, 10% threshold
    body_v1 = "four AA alkaline batteries provide approximately 250 measurement cycles"
    # V2: 300 measurement cycles, 15% threshold
    body_v2 = "four AA alkaline batteries provide approximately 300 measurement cycles"

    hash1 = compute_sha256(body_v1)
    hash2 = compute_sha256(body_v2)

    assert hash1 != hash2, "SHA256 hashes must differ when body text changes"

    # Also verify identical text produces the same hash (deterministic)
    assert compute_sha256(body_v1) == compute_sha256(body_v1), "Same text must always hash identically"


# ──────────────────────────────────────────────
# Test 3: Search API returns matching nodes
# ──────────────────────────────────────────────
def test_search_api():
    client = TestClient(app)

    # Ingest v1 — should succeed on a fresh in-memory database
    ingest_resp = client.post("/ingest?filepath=data/ct200_manual.pdf&version=v1&is_latest=true")
    assert ingest_resp.status_code == 201, "Ingest should return HTTP 201"

    body = ingest_resp.json()
    assert body.get("success") is True, f"Ingest should report success=true, got: {body}"
    assert body.get("nodes_created", 0) > 0, "Ingest should create at least one node"

    # Search for a term that exists in the real manual
    search_resp = client.get("/search?q=oscillometric")
    assert search_resp.status_code == 200

    results = search_resp.json()
    assert len(results) > 0, "Search should return at least one result for 'oscillometric'"

    # The Device Overview node (v1_1) and General Specifications (v1_2.1) both contain 'oscillometric'
    ids_found = {node["id"] for node in results}
    assert "v1_1" in ids_found or "v1_2.1" in ids_found, \
        f"Expected v1_1 or v1_2.1 in search results, got: {ids_found}"
