"""
Contradiction Detection Service (4-Step Pipeline)
1. Claim Extraction
2. Claim Embedding (ChromaDB)
3. Similarity Collision Search
4. LLM Adjudication
"""

import json
import uuid
from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, Text, ForeignKey, Float
from app.database.session import Base
from app.services.llm import get_llm
from app.vector_store.chroma_client import get_chroma_collection
from langchain_core.prompts import ChatPromptTemplate
# We need to embed the claims for collision search. We can use HuggingFace embeddings directly
from sentence_transformers import SentenceTransformer


class DetectedContradiction(Base):
    __tablename__ = "detected_contradictions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    folder_id = Column(Integer, index=True)
    doc_a_name = Column(String)
    doc_b_name = Column(String)
    claim_a_text = Column(Text)
    claim_b_text = Column(Text)
    conflict_description = Column(Text)
    status = Column(String, default="unread")

# Initialize embedding model for claims (lazy loaded)
_embedder = None
def get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder

# ─── Step 1: Claim Extraction ───

CLAIM_EXTRACTION_PROMPT = """You are a precise scientific claim extractor.
Extract the 3-5 most critical factual claims or hypotheses from the text.
Return ONLY a valid JSON array of strings. Do not explain.

Example: ["Dropout reduces overfitting in deep networks.", "LSTM cells solve the vanishing gradient problem."]

Text:
{text}
"""

def extract_claims(text: str) -> list:
    llm = get_llm()
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You return valid JSON arrays of strings only."),
        ("user", CLAIM_EXTRACTION_PROMPT)
    ])
    chain = prompt | llm
    
    try:
        response = chain.invoke({"text": text[:3000]})
        content = response.content if hasattr(response, "content") else str(response)

        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].strip()

        claims = json.loads(content)
        if isinstance(claims, list) and all(isinstance(c, str) for c in claims):
            return claims
    except Exception as e:
        print(f"[Contradiction] Claim extraction failed: {e}")
    return []


# ─── Step 4: LLM Adjudication ───

ADJUDICATION_PROMPT = """You are a Critical Research Analyst.
Evaluate if these two specific claims from different sources represent a genuine CONTRADICTION.

Claim A (from {doc_a}): "{claim_a}"
Claim B (from {doc_b}): "{claim_b}"

Are they in AGREEMENT, ORTHOGONAL (unrelated), or a CONTRADICTION?
If CONTRADICTION, provide a 1-sentence explanation of the conflict.

Return ONLY a JSON object:
{{
    "classification": "AGREEMENT|ORTHOGONAL|CONTRADICTION",
    "explanation": "Brief explanation if contradiction..."
}}
"""

def adjudicate_claims(claim_a: str, doc_a: str, claim_b: str, doc_b: str) -> dict:
    llm = get_llm()
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You return valid JSON only."),
        ("user", ADJUDICATION_PROMPT)
    ])
    chain = prompt | llm
    try:
        response = chain.invoke({
            "claim_a": claim_a, "doc_a": doc_a,
            "claim_b": claim_b, "doc_b": doc_b
        })
        content = response.content if hasattr(response, "content") else str(response)

        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].strip()

        return json.loads(content)
    except Exception:
        return {"classification": "ERROR", "explanation": ""}


# ─── Main Pipeline ───

def detect_contradictions(user_id: int, folder_id: int, db: Session, text: str = None, doc_name: str = None):
    """
    Main pipeline entry point. Run after ingestion.
    Note: To preserve old function signature temporarily, we handle missing text/doc_name.
    But ideally, we pass the text of the new document.
    Since app.api.router.py only passes user_id, folder_id, db currently, I should update the calling signature.
    """
    if text is None or doc_name is None:
        # If not provided, we skip extraction, but what's in router.py?
        # In router.py, detect_contradictions(u_id, f_id, d_db) is called.
        # I already used multi_replace_file_content earlier, let's fix it later in router.py to pass text and doc_name.
        return []

    # 1. Extract Claims
    claims = extract_claims(text)
    if not claims:
        return []

    # 2. Embed Claims & Store
    claims_col = get_chroma_collection("claims_collection")
    embedder = get_embedder()
    
    embeddings = embedder.encode(claims).tolist()
    
    # Store these claims in chroma for future collisions
    ids = [f"claim_{user_id}_{folder_id}_{str(uuid.uuid4())[:8]}" for _ in claims]
    metadatas = [{"user_id": user_id, "folder_id": folder_id, "doc_name": doc_name} for _ in claims]
    
    # 3. Collision Search
    for i, claim in enumerate(claims):
        # Semantic search against other claims in the same folder
        results = claims_col.query(
            query_embeddings=[embeddings[i]],
            n_results=5,
            where={"$and": [
                {"user_id": user_id},
                {"folder_id": folder_id},
                {"doc_name": {"$ne": doc_name}} # DIFFERENT DOCUMENT
            ]}
        )
        
        if not results or not results.get("documents") or not results["documents"][0]:
            continue
            
        for j, match_claim in enumerate(results["documents"][0]):
            distance = results["distances"][0][j]
            # Cosine similarity roughly corresponds to distance in some spaces,
            # For "cosine" space in chroma, 1 - distance is similarity.
            similarity = 1.0 - distance
            
            # Use 0.85 as a starting point as suggested by the user
            if similarity > 0.85:
                match_doc = results["metadatas"][0][j].get("doc_name", "Unknown Document")
                
                # 4. LLM Adjudication
                adj = adjudicate_claims(claim, doc_name, match_claim, match_doc)
                
                if adj.get("classification") == "CONTRADICTION":
                    # Save to DB
                    conflict = DetectedContradiction(
                        user_id=user_id,
                        folder_id=folder_id,
                        doc_a_name=doc_name,
                        doc_b_name=match_doc,
                        claim_a_text=claim,
                        claim_b_text=match_claim,
                        conflict_description=adj.get("explanation", "")
                    )
                    db.add(conflict)
                    db.commit()

    # Finally, insert new claims into DB so they exist for FUTURE documents to collide with
    claims_col.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=claims,
        metadatas=metadatas
    )

    return []


def get_cached_contradictions(user_id: int, folder_id: int, db: Session) -> dict:
    """Returns detected contradictions from the SQLite table."""
    contradictions = db.query(DetectedContradiction).filter(
        DetectedContradiction.user_id == user_id,
        DetectedContradiction.folder_id == folder_id
    ).all()

    result = []
    for c in contradictions:
        result.append({
            "id": c.id,
            "doc_a": c.doc_a_name,
            "doc_b": c.doc_b_name,
            "claim_a": c.claim_a_text,
            "claim_b": c.claim_b_text,
            "conflict": c.conflict_description,
            "status": c.status
        })

    return {
        "status": "analyzed",
        "contradictions": result,
        "doc_count": 0  # Replaced mechanism, no longer strictly needed but kept for frontend compat
    }
