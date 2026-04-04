"""
Learning Gap Analysis Service
Identifies knowledge gaps by converting user chat history into a semantic centroid,
then comparing it against the embeddings of all extracted concepts in the workspace.
"""

import numpy as np
from sqlalchemy.orm import Session
from app.models.memory import ChatSession, ChatMessage
from app.models.graph import ConceptNode
from sentence_transformers import SentenceTransformer

_embedder = None
def get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)

def get_coverage_map(user_id: int, folder_id: int, db: Session) -> dict:
    """
    Computes which concepts have been explored in chat vs which are untouched in the documents.
    Uses semantic similarity rather than exact string matching.
    """
    # 1. Get all concepts in the document set
    nodes = db.query(ConceptNode).filter(
        ConceptNode.user_id == user_id, 
        ConceptNode.folder_id == folder_id
    ).all()
    
    if not nodes:
        return {"explored": [], "gaps": [], "coverage_pct": 0.0}

    # 2. Get all user messages in this folder's sessions
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == user_id,
        ChatSession.folder_id == folder_id
    ).all()
    session_ids = [s.id for s in sessions]

    if not session_ids:
        # User hasn't talked at all -> Everything is a gap
        all_concepts = sorted([n.concept_name for n in nodes])
        return {"explored": [], "gaps": all_concepts, "coverage_pct": 0.0}

    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id.in_(session_ids),
        ChatMessage.role == "user"  # Only check what user explicitly asked about
    ).all()

    # If no messages found, everything is a gap
    if not messages:
        all_concepts = sorted([n.concept_name for n in nodes])
        return {"explored": [], "gaps": all_concepts, "coverage_pct": 0.0}

    # 3. Create Session Centroid vector
    embedder = get_embedder()
    queries = [m.content for m in messages if m.content and len(m.content.split()) > 2]
    if not queries:
        all_concepts = sorted([n.concept_name for n in nodes])
        return {"explored": [], "gaps": all_concepts, "coverage_pct": 0.0}
        
    query_embeddings = embedder.encode(queries)
    session_centroid = np.mean(query_embeddings, axis=0)
    
    # 4. Embed all concepts (can be optimized by caching embeddings)
    concept_texts = [f"{n.concept_name}: {n.definition}" for n in nodes]
    concept_embeddings = embedder.encode(concept_texts)
    
    explored = []
    gaps = []
    
    for i, n in enumerate(nodes):
        # Calculate semantic distance
        sim = cosine_similarity(session_centroid, concept_embeddings[i])
        
        # Threshold: if sim > 0.45 or so, it might be in the centroid's neighborhood
        # Adjust base on empirical results
        if sim > 0.45:
            explored.append((n.concept_name, sim))
        else:
            # We sort gaps by how frequent they are in documents to prioritize important gaps
            gaps.append((n.concept_name, n.frequency))

    # Sort gaps by frequency descending
    gaps.sort(key=lambda x: x[1], reverse=True)
    gaps_names = [g[0] for g in gaps]
    
    # Sort explored alphabetically
    explored_names = sorted([e[0] for e in explored])

    coverage_pct = round((len(explored) / len(nodes)) * 100, 1)

    return {
        "explored": explored_names,
        "gaps": gaps_names,
        "coverage_pct": coverage_pct
    }
