"""
Concept Extractor Service
Extracts semantic knowledge graph nodes and edges from document text using the LLM.
Stores concepts in SQLite ConceptNode and ConceptEdge tables.
"""

import json
from sqlalchemy.orm import Session
from app.models.graph import ConceptNode, ConceptEdge
from app.services.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate


CONCEPT_EXTRACTION_PROMPT = """You are an expert Knowledge Graph Extractor. 
Analyze the following text and extract a semantic concept graph.

Return ONLY a valid JSON object with this exact structure:
{{
  "concepts": [
    {{"name": "concept name", "definition": "short 1-sentence definition"}}
  ],
  "edges": [
    {{"source": "concept name", "relation": "relation-type", "target": "concept name", "provenance": "exact text snippet justifying this relation"}}
  ]
}}

Rules:
- Extract 5-15 important domain concepts (nouns/noun phrases only)
- Each concept name should be 1-4 words, lowercase
- Relation type must be one of: supports, contradicts, enables, is-part-of, requires, relates-to
- Only create edges between concepts you listed in the 'concepts' array
- Do NOT include any explanation, only the JSON

Text to analyze:
{text}
"""

from pydantic import BaseModel, Field

class ConceptModel(BaseModel):
    name: str = Field(description="1-4 word lowercase concept name")
    definition: str = Field(description="Short 1-sentence definition")

class EdgeModel(BaseModel):
    source: str = Field(description="Source concept name")
    relation: str = Field(description="Relation type (supports, contradicts, enables, is-part-of, requires, relates-to)")
    target: str = Field(description="Target concept name")
    provenance: str = Field(description="Exact text snippet justifying this relation")

class ConceptGraphOutput(BaseModel):
    concepts: list[ConceptModel]
    edges: list[EdgeModel]

def extract_concept_graph(
    text: str,
    doc_name: str,
    folder_id: int,
    user_id: int,
    db: Session
) -> dict:
    """
    Uses the LLM to extract concepts and relationships from document text.
    Stores results in SQLite.
    """
    llm = get_llm()
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert Knowledge Graph Extractor. Extract the concepts and relations accurately."),
        ("user", CONCEPT_EXTRACTION_PROMPT)
    ])
    
    # Use Pydantic structured output to enforce schema
    structured_llm = llm.with_structured_output(ConceptGraphOutput)
    chain = prompt | structured_llm

    # Analyze a representative window — first 4000 chars to keep tokens low
    sample = text[:4000]
    try:
        response = chain.invoke({"text": sample})
        
        # response is now a Pydantic object
        concepts = [{"name": c.name, "definition": c.definition} for c in response.concepts]
        edges = [{"source": e.source, "relation": e.relation, "target": e.target, "provenance": e.provenance} for e in response.edges]
    except Exception as e:
        print(f"[ConceptExtractor] Extraction failed for '{doc_name}': {e}")
        return {"concepts": [], "edges": []}

    _store_concepts(concepts, edges, doc_name, folder_id, user_id, db)
    return {"concepts": concepts, "edges": edges}

def _store_concepts(
    concepts: list,
    edges: list,
    doc_name: str,
    folder_id: int,
    user_id: int,
    db: Session
):
    """Persists concept nodes and edges into SQLite for deterministic graph serving."""
    
    # Store each concept node
    concept_id_map = {}
    for concept in concepts:
        name = concept.get("name", "").lower()
        defn = concept.get("definition", "")
        if not name:
            continue
            
        # Deduplication
        existing = db.query(ConceptNode).filter(
            ConceptNode.folder_id == folder_id,
            ConceptNode.concept_name == name
        ).first()
        
        if existing:
            existing.frequency += 1
            concept_id_map[name] = existing.id
        else:
            new_node = ConceptNode(
                user_id=user_id,
                folder_id=folder_id,
                concept_name=name,
                definition=defn,
                frequency=1,
                first_seen_doc=doc_name
            )
            db.add(new_node)
            db.commit()
            db.refresh(new_node)
            concept_id_map[name] = new_node.id

    # Store each edge
    for edge in edges:
        src = edge.get("source", "").lower()
        tgt = edge.get("target", "").lower()
        rel = edge.get("relation", "relates-to")
        prov = edge.get("provenance", "")
        
        if src in concept_id_map and tgt in concept_id_map:
            # Deduplication for edges
            existing_edge = db.query(ConceptEdge).filter(
                ConceptEdge.folder_id == folder_id,
                ConceptEdge.source_node_id == concept_id_map[src],
                ConceptEdge.target_node_id == concept_id_map[tgt],
                ConceptEdge.relation_type == rel
            ).first()
            
            if not existing_edge:
                new_edge = ConceptEdge(
                    folder_id=folder_id,
                    source_node_id=concept_id_map[src],
                    target_node_id=concept_id_map[tgt],
                    relation_type=rel,
                    provenance=prov
                )
                db.add(new_edge)
    
    db.commit()


def get_semantic_graph(user_id: int, folder_id: int = None, db: Session = None) -> dict:
    """
    Reads all concept nodes and edges for a user/folder from SQLite 
    and returns D3/agraph-ready node/link data.
    """
    q_nodes = db.query(ConceptNode).filter(ConceptNode.user_id == user_id)
    q_edges = db.query(ConceptEdge)
    
    if folder_id:
        q_nodes = q_nodes.filter(ConceptNode.folder_id == folder_id)
        q_edges = q_edges.filter(ConceptEdge.folder_id == folder_id)
        
    nodes_data = q_nodes.all()
    edges_data = q_edges.all()

    nodes = []
    for n in nodes_data:
        nodes.append({
            "id": str(n.concept_name), # using name for ID to match edge source/target
            "label": n.concept_name.title(),
            "type": "concept",
            "val": min(10 + (n.frequency * 3), 30),
            "title": n.definition, # tooltip
            "sources": [n.first_seen_doc]
        })

    # We need concept_name to populate the links source/target since the UI code uses concept string names normally, or we switch to IDs entirely
    # The agraph UI receives nodes and edges. As long as edge source/target matches node id, it's fine.
    
    # Pre-fetch nodes dict to map id -> name for edge construction
    # Actually wait! If I just make node id = concept_name in nodes array, I need edge array to also use concept_name.
    # Let me map IDs back to names
    id_to_name = {n.id: n.concept_name for n in nodes_data}
    
    links = []
    for e in edges_data:
        if e.source_node_id in id_to_name and e.target_node_id in id_to_name:
            links.append({
                "source": id_to_name[e.source_node_id],
                "target": id_to_name[e.target_node_id],
                "label": e.relation_type
            })

    return {"nodes": nodes, "links": links}


def get_all_concepts_for_folder(user_id: int, folder_id: int, db: Session) -> list:
    """Returns a flat list of unique concept strings for a folder."""
    nodes = db.query(ConceptNode).filter(
        ConceptNode.user_id == user_id, 
        ConceptNode.folder_id == folder_id
    ).all()
    return sorted([n.concept_name for n in nodes])
