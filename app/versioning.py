from sqlalchemy.orm import Session
from typing import Dict, Any, Tuple, Optional
from app.models import Node, Document
from app.utils import generate_diff_summary

def compare_node(db: Session, node_v2: Node) -> Tuple[bool, Optional[str], Optional[str], str]:
    """
    Compares a version 2 node against its version 1 counterpart.
    Returns (changed, old_hash, new_hash, diff_summary).
    """
    # If the queried node itself is version 1, there is nothing to compare it back to
    if node_v2.version == "v1":
        return False, node_v2.content_hash, node_v2.content_hash, "No changes (this is the original version)"

    # Find the version 1 document
    doc_v1 = db.query(Document).filter(Document.version == "v1").first()
    if not doc_v1:
        return False, None, node_v2.content_hash, "Version 1 document not ingested yet"

    # Find the corresponding node in version 1 by matching title and heading_path
    node_v1 = db.query(Node).filter(
        Node.document_id == doc_v1.id,
        Node.title == node_v2.title,
        Node.heading_path == node_v2.heading_path
    ).first()

    if not node_v1:
        # Check if maybe the heading path changed or if it's completely new
        # Let's check if the heading path exists in v1 with a different title
        node_v1_by_path = db.query(Node).filter(
            Node.document_id == doc_v1.id,
            Node.heading_path == node_v2.heading_path
        ).first()
        if node_v1_by_path:
            return True, node_v1_by_path.content_hash, node_v2.content_hash, f"Title changed from '{node_v1_by_path.title}' to '{node_v2.title}'"
        
        return True, None, node_v2.content_hash, "New node added in version 2"

    # Compare hashes
    if node_v1.content_hash != node_v2.content_hash:
        summary = generate_diff_summary(node_v1.body_text, node_v2.body_text)
        return True, node_v1.content_hash, node_v2.content_hash, summary

    return False, node_v1.content_hash, node_v2.content_hash, "No changes"
