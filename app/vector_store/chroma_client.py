import chromadb
from app.core.config import settings
import os
from llama_index.core import Settings
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)

chroma_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)

# Configure LlamaIndex to use SBERT globally as per the IEEE paper
Settings.embed_model = HuggingFaceEmbedding(model_name="all-MiniLM-L6-v2")

def get_chroma_collection(collection_name: str = "personal_knowledge"):
    return chroma_client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"}
    )
