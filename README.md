# CT-200 Document QA & Selection System

A minimal but complete FastAPI backend application for ingesting manual documents, version comparison, custom selection creation, and LLM-based test generation with staleness detection.

---

## Features
1. **PDF Ingestion**: PyMuPDF-based parser detecting numbered headers (`1`, `1.1`, `2.1.2`, etc.) and reconstructing hierarchy.
2. **Versioning System**: Compares ingested versions strictly by `title + heading_path` and computes SHA256 hashes of body text.
3. **Database**: SQLite (SQLAlchemy) stores documents, versions, parsed nodes, selections, and pinned versions.
4. **Mockable LLM Integration**: Generates exactly 3 QA test cases using Gemini (with a 1-retry fallback). Falls back to mock tests if `GEMINI_API_KEY` is not set.
5. **Robust Generation Storage**: Uses MongoDB if available, otherwise gracefully falls back to local JSON files under `generated_outputs/`.
6. **Staleness Tracking**: Flags test generation as stale if the current version hashes differ from the hashes pinned during selection.

---

## 1. Setup & Install

### Prerequisites
- Python 3.10+
- (Optional) MongoDB instance.

### Installation
Clone this repository and install all dependencies:
```bash
pip install -r requirements.txt
```

---

## 2. Run the Application

Start the local development server:
```bash
uvicorn app.main:app --reload
```
This starts the application on `http://127.0.0.1:8000`. You can access the interactive Swagger documentation at `http://127.0.0.1:8000/docs`.

> [!NOTE]
> On startup, the application checks if `data/ct200_manual.pdf` and `data/ct200_manual_v2.pdf` exist. If missing, it automatically generates them by executing `create_sample_pdfs.py`. These sample PDFs are generated for local development and testing, and can be replaced at any time by the official CT-200 manuals (by saving them to the `data/` directory under the same filenames) without requiring any code modifications.

---

## 3. How to Use the APIs

### A. Ingest Version 1
Ingest the original CT-200 manual as Version 1 (`v1`):
```bash
curl -X POST "http://127.0.0.1:8000/ingest?filepath=data/ct200_manual.pdf&version=v1&is_latest=true"
```

### B. Ingest Version 2
Ingest the updated manual as Version 2 (`v2`) and mark it as the latest document version:
```bash
curl -X POST "http://127.0.0.1:8000/ingest?filepath=data/ct200_manual_v2.pdf&version=v2&is_latest=true"
```
*(Once v2 is ingested, the system compares nodes. You can inspect changes on v2 nodes by matching them to their v1 equivalents).*

### C. Browse and Search
- **Get Top Level Sections**:
  ```bash
  curl http://127.0.0.1:8000/sections?version=v2
  ```
- **Get Node Details & Children**:
  ```bash
  curl http://127.0.0.1:8000/node/v2_2.1
  ```
- **Search Nodes (LIKE Search)**:
  ```bash
  curl "http://127.0.0.1:8000/search?q=Warnings"
  ```
- **Verify Version Changes**:
  ```bash
  curl http://127.0.0.1:8000/changes/v2_2.1
  ```

### D. Create a Selection
Create a selection of nodes pinning them to their version:
```bash
curl -X POST "http://127.0.0.1:8000/selection" \
     -H "Content-Type: application/json" \
     -d '{"name": "Voltage Safety Suite", "node_ids": ["v1_2.1", "v1_2.2"]}'
```
Response returns a `selection_id` (e.g., `1`).

### E. LLM QA Generation
Trigger the LLM generation for a selection (ensure `GEMINI_API_KEY` is in your environment if you want live Gemini calls):
```bash
curl -X POST "http://127.0.0.1:8000/generate/1"
```

### F. Retrieve Generation & Check Staleness
Retrieve the generation metadata, test cases, staleness flag, and changed node list:
```bash
curl http://127.0.0.1:8000/generation/1
```
- **Staleness Logic**: When you fetch this API, it compares the hashes of the pinned nodes in the selection (e.g. `v1_2.1`'s hash at generation time) with the latest version's node hashes (e.g., `v2_2.1`'s hash in the latest document). If they differ, `stale` is returned as `true` along with the list of changed nodes.

---

## 4. Policies

### Duplicate Generation Policy
If you call `POST /generate/{selection_id}` for a selection that already has a generated test suite stored, the system returns the existing output and **does not regenerate**. This saves API tokens and avoids unnecessary cost. To generate new test cases, create a new selection.

---

## 5. How to Run Tests
Run the automated unit tests using:
```bash
python -m pytest
```
Tests validate:
1. Heading hierarchy mapping (parent-child nodes).
2. Content hash alterations upon body changes.
3. Search API query execution.
