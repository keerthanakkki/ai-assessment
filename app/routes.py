import os
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional, Dict, Any

from app.database import get_db, storage
from app.models import Document, Version, Node, Selection, SelectionNode
from app.schemas import (
    NodeBase, NodeDetailResponse, NodeChildSchema,
    SelectionCreate, SelectionResponse, SelectionNodeResponse,
    ChangeResponse, GenerationResponse, TestCase
)
from app.parser import parse_pdf
from app.versioning import compare_node
from app.llm import generate_test_cases_with_retry

router = APIRouter()

@router.post("/ingest", status_code=201)
def ingest_document(
    filepath: Optional[str] = Query(None, description="Path to the PDF file"),
    version: Optional[str] = Query(None, description="Document version string, e.g., v1 or v2"),
    is_latest: bool = Query(False, description="Set as the latest version of the document"),
    db: Session = Depends(get_db)
):
    """
    Ingests a CT-200 manual PDF.
    Enforces that version 1 (v1) cannot be overwritten once ingested.
    """
    # 1. Apply defaults
    if not filepath:
        filepath = "data/ct200_manual.pdf"
    if not version:
        version = "v1"

    # 2. Check existence & auto-create
    if not os.path.exists(filepath):
        # Trigger creation
        try:
            import sys
            import subprocess
            subprocess.run([sys.executable, "create_sample_pdfs.py"], check=True)
        except Exception as e:
            return {
                "success": False,
                "message": f"PDF not found and failed to auto-generate sample PDFs: {str(e)}"
            }

        # Check again
        if not os.path.exists(filepath):
            return {
                "success": False,
                "message": f"PDF not found at {filepath}. Sample PDFs were created automatically. Please retry ingestion."
            }

    # 3. Enforce version 1 lock
    existing_doc = db.query(Document).filter(Document.version == version).first()
    if existing_doc:
        if version == "v1":
            return {
                "success": False,
                "message": "Document version 'v1' has already been ingested and cannot be overwritten."
            }
        else:
            # For other versions, clear existing nodes to allow re-ingestion during testing
            db.delete(existing_doc)
            db.commit()

    # 4. Parse using PyMuPDF
    try:
        parsed_nodes = parse_pdf(filepath, version)
    except Exception as e:
        return {
            "success": False,
            "message": f"Failed to parse PDF: {str(e)}"
        }

    # 5. Save Document record
    doc = Document(filename=os.path.basename(filepath), version=version)
    db.add(doc)
    db.flush()

    # 6. Save Nodes
    for n_data in parsed_nodes:
        node = Node(
            id=n_data["id"],
            document_id=doc.id,
            title=n_data["title"],
            body_text=n_data["body_text"],
            heading_level=n_data["heading_level"],
            parent_id=n_data["parent_id"],
            version=n_data["version"],
            content_hash=n_data["content_hash"],
            heading_path=n_data["heading_path"]
        )
        db.add(node)

    # 7. Manage version records
    if is_latest:
        # Mark all other versions as not latest
        db.query(Version).update({Version.is_latest: False})

    ver_record = db.query(Version).filter(Version.version_string == version).first()
    if ver_record:
        ver_record.is_latest = is_latest
    else:
        ver_record = Version(version_string=version, is_latest=is_latest)
        db.add(ver_record)

    db.commit()
    return {
        "success": True,
        "message": "Document ingested successfully.",
        "nodes_created": len(parsed_nodes)
    }


@router.get("/sections", response_model=List[NodeBase])
def get_sections(
    version: Optional[str] = Query(None, description="Filter by version, defaults to latest version"),
    db: Session = Depends(get_db)
):
    """
    Returns top-level nodes (heading_level = 1).
    """
    if not version:
        latest_ver = db.query(Version).filter(Version.is_latest == True).first()
        if latest_ver:
            version = latest_ver.version_string
        else:
            # Fallback to the first ingested document
            first_doc = db.query(Document).first()
            if not first_doc:
                raise HTTPException(status_code=404, detail="No documents ingested yet.")
            version = first_doc.version

    nodes = db.query(Node).filter(Node.version == version, Node.heading_level == 1).all()
    return nodes


@router.get("/node/{id}", response_model=NodeDetailResponse)
def get_node(id: str, db: Session = Depends(get_db)):
    """
    Returns detailed info of a node, including its children.
    """
    node = db.query(Node).filter(Node.id == id).first()
    if not node:
        raise HTTPException(status_code=404, detail=f"Node not found: {id}")

    # Fetch children
    children = db.query(Node).filter(Node.parent_id == node.id).all()
    children_list = [
        NodeChildSchema(
            id=c.id,
            title=c.title,
            heading_path=c.heading_path,
            heading_level=c.heading_level
        ) for c in children
    ]

    return NodeDetailResponse(
        title=node.title,
        body=node.body_text,
        children=children_list,
        hash=node.content_hash,
        version=node.version
    )


@router.get("/search", response_model=List[NodeBase])
def search_nodes(
    q: str = Query(..., description="Query string to search in titles and body text"),
    db: Session = Depends(get_db)
):
    """
    Simple SQL LIKE search over title and body.
    """
    results = db.query(Node).filter(
        or_(
            Node.title.like(f"%{q}%"),
            Node.body_text.like(f"%{q}%")
        )
    ).all()
    return results


@router.get("/changes/{node_id}", response_model=ChangeResponse)
def get_changes(node_id: str, db: Session = Depends(get_db)):
    """
    Returns changes between this node and its version 1 counterpart.
    """
    node = db.query(Node).filter(Node.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail=f"Node not found: {node_id}")

    changed, old_hash, new_hash, diff_summary = compare_node(db, node)
    return ChangeResponse(
        changed=changed,
        old_hash=old_hash,
        new_hash=new_hash,
        diff_summary=diff_summary
    )


@router.post("/selection", response_model=SelectionResponse)
def create_selection(payload: SelectionCreate, db: Session = Depends(get_db)):
    """
    Creates a new selection of nodes and pins them to their current version.
    """
    # Create the selection record
    selection = Selection(name=payload.name)
    db.add(selection)
    db.flush()

    for nid in payload.node_ids:
        node = db.query(Node).filter(Node.id == nid).first()
        if not node:
            raise HTTPException(status_code=400, detail=f"Invalid node ID: {nid}")

        selection_node = SelectionNode(
            selection_id=selection.id,
            node_id=nid,
            pinned_version=node.version
        )
        db.add(selection_node)

    db.commit()
    db.refresh(selection)

    # Prepare response
    nodes_list = []
    for sn in selection.selection_nodes:
        nodes_list.append(
            SelectionNodeResponse(
                node_id=sn.node_id,
                title=sn.node.title,
                heading_path=sn.node.heading_path,
                pinned_version=sn.pinned_version,
                body_text=sn.node.body_text
            )
        )

    return SelectionResponse(
        id=selection.id,
        name=selection.name,
        created_at=selection.created_at,
        nodes=nodes_list
    )


@router.get("/selection/{id}", response_model=SelectionResponse)
def get_selection(id: int, db: Session = Depends(get_db)):
    """
    Returns selection metadata and associated nodes.
    """
    selection = db.query(Selection).filter(Selection.id == id).first()
    if not selection:
        raise HTTPException(status_code=404, detail=f"Selection not found: {id}")

    nodes_list = []
    for sn in selection.selection_nodes:
        nodes_list.append(
            SelectionNodeResponse(
                node_id=sn.node_id,
                title=sn.node.title,
                heading_path=sn.node.heading_path,
                pinned_version=sn.pinned_version,
                body_text=sn.node.body_text
            )
        )

    return SelectionResponse(
        id=selection.id,
        name=selection.name,
        created_at=selection.created_at,
        nodes=nodes_list
    )


@router.post("/generate/{selection_id}")
def generate_tests_for_selection(selection_id: int, db: Session = Depends(get_db)):
    """
    Generates exactly 3 QA test cases based on selection content.
    Returns existing generation output if it exists (Duplicate Generation Policy).
    Stores output in MongoDB (or local files fallback).
    """
    # 1. Duplicate Generation Policy check
    existing_gen = storage.get_generation(selection_id)
    if existing_gen:
        print(f"Returning cached generation for selection {selection_id}")
        return {
            "selection_id": selection_id,
            "generated_test_cases": existing_gen.get("generated_test_cases"),
            "pinned_node_hashes": existing_gen.get("pinned_node_hashes")
        }

    # 2. Retrieve Selection
    selection = db.query(Selection).filter(Selection.id == selection_id).first()
    if not selection:
        raise HTTPException(status_code=404, detail=f"Selection not found: {selection_id}")

    # 3. Gather body text and hashes
    node_texts = []
    pinned_hashes = {}
    for sn in selection.selection_nodes:
        node_texts.append(sn.node.body_text)
        pinned_hashes[sn.node_id] = sn.node.content_hash

    if not node_texts:
        raise HTTPException(status_code=400, detail="Selected nodes contain no text.")

    # 4. Prompt LLM with retry-once logic
    try:
        test_cases = generate_test_cases_with_retry(node_texts)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # 5. Store generated output
    data_to_store = {
        "selection_id": selection_id,
        "generated_test_cases": test_cases,
        "pinned_node_hashes": pinned_hashes
    }
    storage.save_generation(selection_id, data_to_store)

    return data_to_store


@router.get("/generation/{selection_id}", response_model=GenerationResponse)
def get_generation_for_selection(selection_id: int, db: Session = Depends(get_db)):
    """
    Returns selection info, generated test cases, stale status, and changed nodes.
    """
    selection = db.query(Selection).filter(Selection.id == selection_id).first()
    if not selection:
        raise HTTPException(status_code=404, detail=f"Selection not found: {selection_id}")

    # Retrieve stored generated test cases
    gen_data = storage.get_generation(selection_id)
    if not gen_data:
        raise HTTPException(
            status_code=404, 
            detail=f"No generated tests found for selection: {selection_id}. Please call POST /generate first."
        )

    # Get latest version document
    latest_doc = db.query(Document).join(Version, Document.version == Version.version_string).filter(Version.is_latest == True).first()
    
    stale = False
    changed_nodes = []
    stored_hashes = gen_data.get("pinned_node_hashes", {})

    # Check staleness: Compare stored hashes of pinned nodes with latest version hashes
    for sn in selection.selection_nodes:
        node_id = sn.node_id
        pinned_node = sn.node
        stored_hash = stored_hashes.get(node_id)

        # Look up corresponding node in latest document version using title + heading_path
        latest_node = None
        if latest_doc:
            latest_node = db.query(Node).filter(
                Node.document_id == latest_doc.id,
                Node.title == pinned_node.title,
                Node.heading_path == pinned_node.heading_path
            ).first()

        if not latest_node:
            # Node does not exist in latest document
            stale = True
            changed_nodes.append({
                "node_id": node_id,
                "title": pinned_node.title,
                "old_hash": stored_hash,
                "new_hash": None,
                "status": "deleted_in_latest"
            })
        elif latest_node.content_hash != stored_hash:
            stale = True
            changed_nodes.append({
                "node_id": node_id,
                "title": pinned_node.title,
                "old_hash": stored_hash,
                "new_hash": latest_node.content_hash,
                "status": "modified_in_latest"
            })

    # Prepare selection info response
    selection_nodes_resp = []
    for sn in selection.selection_nodes:
        selection_nodes_resp.append(
            SelectionNodeResponse(
                node_id=sn.node_id,
                title=sn.node.title,
                heading_path=sn.node.heading_path,
                pinned_version=sn.pinned_version,
                body_text=sn.node.body_text
            )
        )

    selection_info = {
        "id": selection.id,
        "name": selection.name,
        "created_at": selection.created_at,
        "nodes": selection_nodes_resp
    }

    test_cases_list = [
        TestCase(
            title=tc.get("title", ""),
            steps=tc.get("steps", ""),
            expected_result=tc.get("expected_result", "")
        ) for tc in gen_data.get("generated_test_cases", [])
    ]

    return GenerationResponse(
        selection=selection_info,
        generated_test_cases=test_cases_list,
        stale=stale,
        changed_nodes=changed_nodes
    )
