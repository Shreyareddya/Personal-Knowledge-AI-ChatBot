import chromadb
from app.core.config import settings
import os

os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)

chroma_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)

def get_chroma_collection(collection_name: str = "personal_knowledge"):
    return chroma_client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"}
    )
