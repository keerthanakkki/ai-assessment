# Approach Document (APPROACH.md)

This document outlines the architectural decisions, design patterns, trade-offs, and critical considerations for the CT-200 Document QA & Selection System.

---

## 1. Architecture
The application is built as a single, lightweight FastAPI service communicating with:
1. **SQLite (via SQLAlchemy ORM)**: Used for storing relational document mappings, parsed manual hierarchies, user selections, and historical versioning links.
2. **MongoDB (via pymongo) / Local JSON File Storage**: Abstracted via a unified storage wrapper (`GeneratedOutputStorage`). If MongoDB is unavailable (e.g. no connection or environment variable `MONGODB_URI` unset), the app gracefully defaults to saving and reading JSON files in `generated_outputs/`.

---

## 2. Parser Strategy
- **Library**: `PyMuPDF` (`fitz`) extracts text pages sequentially.
- **Heading Detection**: Utilizes regular expressions matching numbered headers (e.g., `^(\d+(?:\.\d+)*)\s+(.+)$`).
- **Hierarchy Reconstruction**: Builds parent-child links programmatically by comparing prefix hierarchies. For example, a heading path of `2.1.3` will search for a parent node in the same document with path `2.1`. If found, `parent_id` is linked.

---

## 3. Version Matching Strategy
- **Comparison Key**: Node matching is strictly performed using `title + heading_path` (e.g. `"Warnings"` + `"2.1"`).
- **Modification Check**: If a node in Version 2 matches a node in Version 1 on the comparison key, their SHA256 content hashes are compared.
- **Change Flag**: If hashes match, they represent the same logical node. If hashes differ, the Version 2 node is flagged as changed.

---

## 4. Why Chosen Technologies
- **SHA256**: Provides a reliable, collision-resistant cryptographic hash of body text to instantly detect modifications without manual string parsing or alignment.
- **SQLite**: Self-contained, serverless database engine requiring zero setup or installation overhead, making it ideal for clean, portable codebases.
- **MongoDB**: Schema-less document storage allowing rich JSON storage of generated test suites without rigid table migrations.

---

## 5. LLM Prompt Design & Retry Strategy
- **Prompting**: Prompts Gemini using the `gemini-1.5-flash` model. Prompts are structured to request exactly 3 QA test cases in a strict, parsable JSON array format containing `title`, `steps`, and `expected_result`.
- **Validation**: Enforces strict format checks: validating JSON parsing, ensuring array length is exactly 3, and verifying object key presence and types.
- **Retry Strategy**: If JSON validation fails or the connection errors, the application retries **exactly once**. If the second attempt fails, it bubbles up an HTTP 500 error.
- **Mock Fallback**: If `GEMINI_API_KEY` is not present, a mock generator generates content-aware mock tests locally to allow complete end-to-end dry testing offline.

---

## 6. Decision Log / Answers

### What part is most likely to silently fail?
- **PDF Text Flow / Extraction**: PyMuPDF extracts text as it flows in the PDF. If the PDF generator writes a header split across pages or with unconventional spacing, the regex might fail to capture the heading or split the body text, resulting in a flat or missing node hierarchy.

### What simplification was made?
- **No Fuzzy Matching**: Node comparison between versions is strictly binary on `title + heading_path`. If a heading path changes (e.g. `2.1` becomes `2.2`) or if a title is renamed, it is treated as a delete/add operation instead of a rename.
- **No Table/Figure Extraction**: Tables and images are treated as flat text flow or ignored.

### What input is unsupported?
- PDFs containing only scanned images (no selectable text / OCR layer).
- Multi-column PDFs where text flows across columns (which can break header parsing order).
- Headers with non-standard numbering schemes (e.g. Roman numerals or unnumbered bold text).
