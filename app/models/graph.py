from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database.session import Base

class ConceptNode(Base):
    __tablename__ = "concept_nodes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    folder_id = Column(Integer, ForeignKey("folders.id"), index=True)
    concept_name = Column(String, index=True)
    definition = Column(String)
    frequency = Column(Integer, default=1)
    
    # Store the filename or identifier where it was first extracted
    first_seen_doc = Column(String)

class ConceptEdge(Base):
    __tablename__ = "concept_edges"

    id = Column(Integer, primary_key=True, index=True)
    folder_id = Column(Integer, ForeignKey("folders.id"), index=True)
    source_node_id = Column(Integer, ForeignKey("concept_nodes.id"))
    target_node_id = Column(Integer, ForeignKey("concept_nodes.id"))
    
    # Types: supports, contradicts, enables, is-part-of, requires, relates-to
    relation_type = Column(String, index=True)
    provenance = Column(String) # Stored text snippet justifying the relationship

    source_node = relationship("ConceptNode", foreign_keys=[source_node_id])
    target_node = relationship("ConceptNode", foreign_keys=[target_node_id])
