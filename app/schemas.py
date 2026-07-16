from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

class NodeBase(BaseModel):
    id: str
    title: str
    body_text: str
    heading_level: int
    parent_id: Optional[str] = None
    version: str
    content_hash: str
    heading_path: str

    class Config:
        from_attributes = True


class NodeChildSchema(BaseModel):
    id: str
    title: str
    heading_path: str
    heading_level: int

    class Config:
        from_attributes = True


class NodeDetailResponse(BaseModel):
    title: str
    body: str
    children: List[NodeChildSchema]
    hash: str
    version: str


class SelectionCreate(BaseModel):
    name: str
    node_ids: List[str] = Field(..., min_items=1)


class SelectionNodeResponse(BaseModel):
    node_id: str
    title: str
    heading_path: str
    pinned_version: str
    body_text: str


class SelectionResponse(BaseModel):
    id: int
    name: str
    created_at: datetime
    nodes: List[SelectionNodeResponse]


class ChangeResponse(BaseModel):
    changed: bool
    old_hash: Optional[str] = None
    new_hash: Optional[str] = None
    diff_summary: str


class TestCase(BaseModel):
    title: str
    steps: str
    expected_result: str


class GenerationResponse(BaseModel):
    selection: Dict[str, Any]
    generated_test_cases: List[TestCase]
    stale: bool
    changed_nodes: List[Dict[str, Any]]
