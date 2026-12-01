import os
import fitz  # PyMuPDF
from app.vector_store.chroma_client import get_chroma_collection
import uuid


# ─── Text Extraction ──────────────────────────────────────────────────────────

def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from a PDF document using PyMuPDF."""
    text = ""
    with fitz.open(file_path) as doc:
        for page in doc:
            text += page.get_text()
    return text


def extract_text_from_txt(file_path: str) -> str:
    """Extract text from a plain .txt file."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def extract_text_from_docx(file_path: str) -> str:
    """Extract text from a .docx file using python-docx."""
    try:
        from docx import Document
    except ImportError:
        raise RuntimeError("python-docx is not installed. Run: pip install python-docx")
    doc = Document(file_path)
    return "\n".join(para.text for para in doc.paragraphs if para.text.strip())


def extract_text(file_path: str) -> str:
    """Route to the correct extractor based on file extension."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext == ".txt":
        return extract_text_from_txt(file_path)
    elif ext == ".docx":
        return extract_text_from_docx(file_path)
    else:
        raise ValueError(f"Unsupported file type: '{ext}'")


# ─── Ingestion ────────────────────────────────────────────────────────────────

from llama_index.core import Document, VectorStoreIndex, StorageContext
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.core.node_parser import SentenceSplitter

def extract_metadata_with_llm(text: str) -> dict:
    """Uses the LLM to analyze the document and extract key metadata (Subject, Summary, Entities)."""
    from app.services.llm import get_llm
    from langchain_core.prompts import ChatPromptTemplate
    
    # Analyze only the beginning of the text to save tokens/time
    sample_text = text[:3000]
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a Research Document Analyzer. Extract metadata from the following text sample in JSON format: {'subject': string, 'summary': string, 'keywords': [string]}."),
        ("user", "Text Fragment: {text}")
    ])
    
    llm = get_llm()
    chain = prompt | llm
    
    try:
        response = chain.invoke({"text": sample_text})
        content = response.content if hasattr(response, "content") else str(response)
        # Handle some LLMs returning Markdown blocks
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].strip()
            
        data = json.loads(content)
        return {
            "subject": data.get("subject", "General"),
            "summary": data.get("summary", "No summary available."),
            "keywords": ", ".join(data.get("keywords", []))
        }
    except Exception as e:
        print(f"Metadata Extraction Error: {e}")
        return {"subject": "General", "summary": "Error during analysis.", "keywords": ""}


import json
# ─── Unified Ingestion Helper ──────────────────────────────────────────────────

def _index_content(text: str, metadata: dict):
    """Internal helper to chunk and index content into ChromaDB."""
    from app.core.config import settings
    from llama_index.embeddings.openai import OpenAIEmbedding

    collection = get_chroma_collection()
    
    # Configure storage context with Chroma
    vector_store = ChromaVectorStore(chroma_collection=collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)
    
    # Smart Recursive Chunking (1000 size / 200 overlap)
    splitter = SentenceSplitter(chunk_size=1000, chunk_overlap=200)
    
    doc = Document(text=text, metadata=metadata)
    
    embed_model = None
    if settings.OPENAI_API_KEY:
        embed_model = OpenAIEmbedding(api_key=settings.OPENAI_API_KEY)

    # Index the document using OpenAI embeddings if configured
    VectorStoreIndex.from_documents(
        [doc], 
        storage_context=storage_context,
        transformations=[splitter],
        embed_model=embed_model
    )
    return {"status": "success"}


def ingest_document(file_path: str, user_id: int, folder_id: int, subject: str = "General"):
    """
    Extracts text, analyzes with AI, and adds embeddings to ChromaDB.
    """
    text = extract_text(file_path)
    if not text.strip():
        return {"status": "warning", "message": "No text found in document"}

    extracted_metadata = extract_metadata_with_llm(text)
    final_subject = extracted_metadata["subject"] if extracted_metadata["subject"] != "General" else subject
    
    metadata = {
        "user_id": user_id,
        "folder_id": folder_id,
        "subject": final_subject,
        "file_name": os.path.basename(file_path),
        "source_type": "file",
        "ai_summary": extracted_metadata["summary"],
        "ai_keywords": extracted_metadata["keywords"]
    }
    
    return _index_content(text, metadata)


def ingest_url(url: str, user_id: int, folder_id: int):
    """Scrapes a URL and indexes its content."""
    from app.services.scraper import scrape_url
    result = scrape_url(url)
    
    if "error" in result:
        return result
        
    text = result["text"]
    extracted_metadata = extract_metadata_with_llm(text)
    
    metadata = {
        "user_id": user_id,
        "folder_id": folder_id,
        "subject": extracted_metadata["subject"],
        "file_name": result["title"],
        "source_url": url,
        "source_type": "web",
        "ai_summary": extracted_metadata["summary"],
        "ai_keywords": extracted_metadata["keywords"]
    }
    
    return _index_content(text, metadata)


def ingest_youtube(url: str, user_id: int, folder_id: int):
    """Extracts YouTube transcript and indexes its content."""
    from app.services.youtube import get_youtube_transcript
    result = get_youtube_transcript(url)
    
    if "error" in result:
        return result
        
    text = result["text"]
    # We might want a specialized prompt for video summaries, but let's reuse metadata extraction for now
    extracted_metadata = extract_metadata_with_llm(text[:5000]) # Videos can be very long
    
    metadata = {
        "user_id": user_id,
        "folder_id": folder_id,
        "subject": extracted_metadata["subject"],
        "file_name": result["title"],
        "source_url": url,
        "source_type": "video",
        "video_id": result["video_id"],
        "ai_summary": extracted_metadata["summary"],
        "ai_keywords": extracted_metadata["keywords"]
    }
    
    return _index_content(text, metadata)
