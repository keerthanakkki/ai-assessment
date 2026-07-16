from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    filename = Column(String, nullable=False)
    version = Column(String, nullable=False)  # e.g., "v1", "v2"
    ingested_at = Column(DateTime, default=datetime.utcnow)

    nodes = relationship("Node", back_populates="document", cascade="all, delete-orphan")


class Version(Base):
    __tablename__ = "versions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    version_string = Column(String, unique=True, nullable=False)  # e.g., "v1", "v2"
    is_latest = Column(Boolean, default=False)


class Node(Base):
    __tablename__ = "nodes"

    id = Column(String, primary_key=True)  # unique composite string like "v1_1.1"
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    title = Column(String, nullable=False)
    body_text = Column(Text, nullable=False)
    heading_level = Column(Integer, nullable=False)
    parent_id = Column(String, ForeignKey("nodes.id"), nullable=True)
    version = Column(String, nullable=False)  # e.g., "v1", "v2"
    content_hash = Column(String, nullable=False)  # SHA256 of body_text
    heading_path = Column(String, nullable=False)  # e.g., "1", "1.1", "2.1.3"

    document = relationship("Document", back_populates="nodes")
    
    # Self-referential relationship for parent/children hierarchy
    parent = relationship("Node", remote_side=[id], backref="children_nodes")

    @property
    def children(self):
        return self.children_nodes


class Selection(Base):
    __tablename__ = "selections"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    selection_nodes = relationship("SelectionNode", back_populates="selection", cascade="all, delete-orphan")


class SelectionNode(Base):
    __tablename__ = "selection_nodes"

    selection_id = Column(Integer, ForeignKey("selections.id"), primary_key=True)
    node_id = Column(String, ForeignKey("nodes.id"), primary_key=True)
    pinned_version = Column(String, nullable=False)  # e.g. "v1"

    selection = relationship("Selection", back_populates="selection_nodes")
    node = relationship("Node")
