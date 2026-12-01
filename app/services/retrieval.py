"""
Advanced Retrieval Service
Provides high-quality context retrieval with:
- Vector similarity search (ChromaDB)
- Lightweight cross-encoder re-ranking on top-K results for quality consistency
- Strict folder/subject/document isolation via metadata filters
"""

from app.vector_store.chroma_client import get_chroma_collection
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.core import VectorStoreIndex
from llama_index.core.vector_stores import MetadataFilters, ExactMatchFilter

_index_cache = None
_cross_encoder_cache = None


def get_index():
    global _index_cache
    if _index_cache is None:
        from app.core.config import settings
        from llama_index.embeddings.openai import OpenAIEmbedding

        collection = get_chroma_collection()
        vector_store = ChromaVectorStore(chroma_collection=collection)

        embed_model = None
        if settings.OPENAI_API_KEY:
            embed_model = OpenAIEmbedding(api_key=settings.OPENAI_API_KEY)

        _index_cache = VectorStoreIndex.from_vector_store(vector_store, embed_model=embed_model)
    return _index_cache


def _get_cross_encoder():
    """Lazy-load a lightweight cross-encoder for re-ranking. Cached globally."""
    global _cross_encoder_cache
    if _cross_encoder_cache is None:
        try:
            from sentence_transformers import CrossEncoder
            _cross_encoder_cache = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
            print("[Retrieval] Cross-encoder loaded successfully.")
        except Exception as e:
            print(f"[Retrieval] Cross-encoder unavailable, falling back to vector-only: {e}")
            _cross_encoder_cache = False  # Sentinel: tried and failed
    return _cross_encoder_cache


def _rerank_with_cross_encoder(query: str, results: list, top_n: int = 5, enable_rerank: bool = False) -> list:
    """
    Re-ranks top results using a lightweight cross-encoder.
    Set enable_rerank=False by default to optimize for speed over perfect ranking.
    When enabled, only runs on top K results so latency is minimal (~0.1s per call).
    """
    if not enable_rerank:
        # Skip re-ranking by default for speed. Vector scores are usually sufficient.
        return results[:top_n]
    
    encoder = _get_cross_encoder()
    if not encoder or encoder is False:
        return results[:top_n]

    try:
        pairs = [[query, r["content"]] for r in results]
        scores = encoder.predict(pairs)
        for i, score in enumerate(scores):
            results[i]["rerank_score"] = float(score)
        results.sort(key=lambda x: x.get("rerank_score", 0), reverse=True)
        return results[:top_n]
    except Exception as e:
        print(f"[Retrieval] Re-ranking failed, using vector scores: {e}")
        return results[:top_n]


def retrieve_advanced_context(
    query: str, 
    user_id: int, 
    folder_id: int = None, 
    mode: str = "project", 
    subject: str = None,
    document_name: str = None,
    top_k: int = 5,
    enable_rerank: bool = False
) -> list[dict]:
    """
    Fast retrieval pipeline optimized for <1s latency:
    1. Vector search with metadata isolation (top_k=5)
    2. Optional cross-encoder re-rank (disabled by default for speed)
    
    Args:
        enable_rerank: Set to True for "High Quality" mode (adds ~0.1-0.3s)
    """
    import time
    start_time = time.time()
    
    index = get_index()
    
    # Build filter criteria
    filters = [ExactMatchFilter(key="user_id", value=user_id)]
    
    # Strict scope isolation
    if mode == "folder" and folder_id:
        filters.append(ExactMatchFilter(key="folder_id", value=folder_id))
    elif mode == "project" and folder_id:
        filters.append(ExactMatchFilter(key="folder_id", value=folder_id))
    elif mode == "subject" and subject:
        filters.append(ExactMatchFilter(key="subject", value=subject))
    elif mode == "document" and document_name:
        filters.append(ExactMatchFilter(key="file_name", value=document_name))
    elif mode == "career":
        filters.append(ExactMatchFilter(key="module", value="career"))
    elif folder_id:
        # Default: scope to folder
        filters.append(ExactMatchFilter(key="folder_id", value=folder_id))
        
    metadata_filters = MetadataFilters(filters=filters)
    
    # Phase 1: Fast vector retrieval
    vector_retriever = index.as_retriever(similarity_top_k=top_k, filters=metadata_filters)
    initial_nodes = vector_retriever.retrieve(query)
    
    if not initial_nodes:
        return []

    results = []
    for node in initial_nodes:
        score = node.score or 0
        # Filter out low-confidence results (cosine similarity < 0.5)
        if score < 0.5:
            continue
        
        confidence = "High" if score > 0.7 else ("Medium" if score > 0.5 else "Low")
        
        results.append({
            "content": node.get_content(),
            "source": node.metadata.get("file_name", "Unknown"),
            "subject": node.metadata.get("subject", "General"),
            "score": score,
            "confidence": confidence,
            "source_type": node.metadata.get("source_type", "file")
        })
    
    if not results:
        return []
        
    # Sort by vector score
    results.sort(key=lambda x: x["score"], reverse=True)
    
    # Phase 2: Optional re-ranking
    final_results = _rerank_with_cross_encoder(query, results, top_n=top_k, enable_rerank=enable_rerank)
    
    elapsed = time.time() - start_time
    print(f"[Retrieval] Query processed in {elapsed:.3f}s (rerank={enable_rerank})")
    
    return final_results


def retrieve_context(
    query: str, 
    user_id: int, 
    folder_id: int = None, 
    mode: str = "project", 
    subject: str = None,
    document_name: str = None,
    top_k: int = 3
) -> list[str]:
    """Backwards compatibility: Returns only text strings."""
    results = retrieve_advanced_context(query, user_id, folder_id, mode, subject, document_name, top_k)
    return [r["content"] for r in results]
