import re
import fitz  # PyMuPDF
from typing import List, Dict, Any
from app.utils import compute_sha256

def parse_pdf(filepath: str, version: str) -> List[Dict[str, Any]]:
    """
    Parses a CT-200 manual PDF and returns a list of dictionaries,
    each representing a document section node.
    """
    doc = fitz.open(filepath)
    lines = []
    for page in doc:
        text = page.get_text()
        lines.extend(text.splitlines())

    nodes = []
    current_node = None

    # Heading regex: matches "1. Device Overview" or "2.1 Intended Use"
    # Requires the title to start with an uppercase letter to avoid matching
    # numbered list items in body text (e.g., "1. Normal: systolic < 120")
    heading_pattern = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+([A-Z].+)$")

    for line in lines:
        line = line.strip()
        if not line:
            continue

        match = heading_pattern.match(line)
        if match:
            # We found a new heading. Save the active node if any.
            if current_node:
                current_node["body_text"] = current_node["body_text"].strip()
                current_node["content_hash"] = compute_sha256(current_node["body_text"])
                nodes.append(current_node)

            heading_path = match.group(1)
            title = match.group(2).strip()
            level = len(heading_path.split("."))

            current_node = {
                "id": f"{version}_{heading_path}",
                "title": title,
                "body_text": "",
                "heading_level": level,
                "parent_id": None,
                "version": version,
                "content_hash": "",
                "heading_path": heading_path
            }
        else:
            # It's body text for the current node.
            if current_node:
                if current_node["body_text"]:
                    current_node["body_text"] += "\n" + line
                else:
                    current_node["body_text"] = line

    # Save the final node
    if current_node:
        current_node["body_text"] = current_node["body_text"].strip()
        current_node["content_hash"] = compute_sha256(current_node["body_text"])
        nodes.append(current_node)

    # Reconstruct hierarchy by mapping parent_id based on heading path
    for node in nodes:
        path_parts = node["heading_path"].split(".")
        if len(path_parts) > 1:
            parent_path = ".".join(path_parts[:-1])
            parent_id = f"{version}_{parent_path}"
            # Verify if this parent exists in the parsed nodes
            if any(n["id"] == parent_id for n in nodes):
                node["parent_id"] = parent_id

    return nodes
