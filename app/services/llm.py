from langchain_openai import ChatOpenAI
from langchain_community.llms import Ollama
from langchain_core.prompts import ChatPromptTemplate
from fastapi import HTTPException
from app.core.config import settings
import os
import json
import time

def log_timing(label, start_time):
    duration = time.time() - start_time
    print(f"DEBUG: {label} took {duration:.4f}s")

# Global cache to reuse LLM instances
_llm_cache = {}

class MockLLM:
    """A simulated LLM for development and testing when API keys or storage are unavailable."""
    def __init__(self, model_name="mock"):
        self.model_name = model_name

    def invoke(self, prompt_input):
        # Extremely basic simulation that extracts a "question" from the chat prompt if possible
        # In a real RAG scenario, it would just acknowledge the context.
        return type('obj', (object,), {'content': f" [MOCK MODE] Here is the answer. (This is a simulated response because the Gemini API returned 'NOT_FOUND'). \n\nQuery: {prompt_input}"})

    def stream(self, prompt_input):
        response_text = f" [MOCK MODE] This is a streaming response simulation for your NLP project."
        for word in response_text.split():
            yield type('obj', (object,), {'content': word + " "})

def get_llm():
    provider = settings.LLM_PROVIDER
    if settings.USE_LOCAL_LLM or provider == "local":
        provider = "local"
    
    if provider in _llm_cache:
        return _llm_cache[provider]

    llm_instance = None
    if provider == "local":
        llm_instance = Ollama(model="phi")
    
    elif provider == "anthropic":
        if not settings.ANTHROPIC_API_KEY:
            raise HTTPException(status_code=400, detail="ANTHROPIC_API_KEY is missing in your .env file.")
        from langchain_anthropic import ChatAnthropic
        llm_instance = ChatAnthropic(model="claude-3-opus-20240229", anthropic_api_key=settings.ANTHROPIC_API_KEY, temperature=0)
        
    elif provider == "gemini":
        if not settings.GOOGLE_API_KEY:
             return MockLLM()
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            llm_instance = ChatGoogleGenerativeAI(
                model="gemini-flash-latest", # Verified string from listModels
                google_api_key=settings.GOOGLE_API_KEY, 
                temperature=0.2,
                request_timeout=60
            )
        except Exception:
            if settings.OPENAI_API_KEY:
                try:
                    llm_instance = ChatOpenAI(
                        temperature=0.2, 
                        openai_api_key=settings.OPENAI_API_KEY,
                        request_timeout=60
                    )
                except Exception:
                    return MockLLM()
            else:
                return MockLLM()

    elif provider == "mock":
        return MockLLM()
    
    else:
        llm_instance = ChatOpenAI(
            temperature=0, 
            openai_api_key=settings.OPENAI_API_KEY,
            request_timeout=60
        )

    _llm_cache[provider] = llm_instance
    return llm_instance

def generate_answer(
    query: str, 
    user_id: int, 
    folder_id: int, 
    session_history: str = "",
    retrieval_mode: str = "project",
    subject: str = None,
    document_name: str = None,
    user_profile: str = "",
    socratic_mode: bool = False
) -> str:
    """
    Combines retrieved context (based on mode) and session memory to generate a response.
    Includes advanced citation logic.
    """
    from app.services.retrieval import retrieve_advanced_context
    context_text = ""
    sources = []
    
    if retrieval_mode != "overall":
        context_data = retrieve_advanced_context(
            query, 
            user_id, 
            folder_id, 
            mode=retrieval_mode, 
            subject=subject, 
            document_name=document_name
        )
        if not context_data:
            context_text = "No relevant documents found. Instruction: DO NOT speculate. Politely inform the user that their uploaded documents do not contain the answer."
        else:
            chunks = []
            for i, item in enumerate(context_data):
                chunks.append(f"[{i+1}] (Source: {item['source']}) {item['content']}")
                sources.append(item['source'])
            context_text = "\n\n".join(chunks)
    else:
        context_text = "General Knowledge Mode: No specific local documents are being used."
    
    system_instr = (
        "You are PK-AI, an intelligent Personal Knowledge Assistant.\n\n"
        "GROUNDING RULES:\n"
        "1. Use the provided [n] context chunks to answer.\n"
        "2. You MUST cite your sources using [n] within your answer.\n"
        "3. Every answer MUST end with a '### BIBLIOGRAPHY' section listing unique sources used.\n"
        "4. If no citations are possible, state you have no local data.\n\n"
        f"Student Profile:\n{user_profile}"
    )
    
    if retrieval_mode == "career":
        system_instr = (
            "You are an elite Career & Placement Advisor.\n\n"
            "GROUNDING RULES:\n"
            "1. Focus your advice entirely on placement preparation, career roadmaps, interview skills, and professional growth.\n"
            "2. Be concise, actionable, and structured.\n"
            "3. If provided with context chunks, use them. Otherwise, rely on your elite industry knowledge.\n\n"
            f"Student Profile:\n{user_profile}"
        )
    
    if socratic_mode:
        system_instr = (
            "You are a Socratic tutor.\n\n"
            "GROUNDING RULES:\n"
            "1. Before explaining, ask the user ONE probing question to assess their current understanding.\n"
            "2. After they respond, either correct misconceptions or build on their answer. Do NOT give the direct answer yet.\n"
            "3. ESCAPE HATCH: If the user explicitly asks for the direct answer, expresses frustration, or fails to answer correctly twice, drop the Socratic approach and provide a clear, direct answer summarizing the source.\n"
            "4. Use the provided context if applicable to form your questions.\n\n"
            f"Student Profile:\n{user_profile}"
        )

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_instr),
        ("user", "Context Chunks:\n{context}\n\nChat History:\n{history}\n\nQuestion: {question}")
    ])
    
    llm = get_llm()
    chain = prompt | llm
    try:
        response = chain.invoke({
            "context": context_text,
            "history": session_history,
            "question": query
        })
        content = response.content if hasattr(response, "content") else str(response)
        if isinstance(content, list):
            content = " ".join([c.get("text", str(c)) if isinstance(c, dict) else str(c) for c in content])
        return str(content)
    except Exception as e:
        return f"⚠️ **LLM Error:** {str(e)}"

def stream_answer(
    query: str, 
    user_id: int, 
    folder_id: int, 
    session_history: str = "",
    retrieval_mode: str = "project",
    subject: str = None,
    document_name: str = None,
    user_profile: str = "",
    socratic_mode: bool = False
):
    """
    Generator for streaming LLM responses with citations and confidence metadata.
    Yields:
    1. A dictionary containing 'sources' metadata.
    2. Strings containing the LLM response text.
    """
    from app.services.retrieval import retrieve_advanced_context
    context_text = ""
    sources_metadata = []
    
    if retrieval_mode != "overall":
        context_data = retrieve_advanced_context(
            query, 
            user_id, 
            folder_id, 
            mode=retrieval_mode, 
            subject=subject, 
            document_name=document_name
        )
        
        # Strict Sentinel Check: Enforce no-hallucination threshold
        if not context_data or max([c.get('score', 0) for c in context_data]) < 0.6:
            context_text = "[NO_CONTEXT_FOUND] Instruction: The user's documents do not contain this information. STOP and reply only with: 'I'm sorry, but I couldn't find any information about this in your research library.'"
        else:
            chunks = []
            for i, item in enumerate(context_data):
                chunks.append(f"[{i+1}] (Source: {item['source']}) {item['content']}")
                sources_metadata.append({
                    "source": item['source'],
                    "confidence": item['confidence'],
                    "score": item['score']
                })
            context_text = "\n\n".join(chunks)
    else:
        context_text = "General Knowledge Mode: No specific local documents are being used."
    
    # Yield metadata first
    yield {"sources": sources_metadata}

    system_instr = (
        "You are PK-AI, an intelligent Personal Knowledge Assistant.\n\n"
        "GROUNDING RULES:\n"
        "1. Use the provided [n] context chunks to answer.\n"
        "2. You MUST cite your sources using [n] within your answer.\n"
        "3. Every answer MUST end with a '### BIBLIOGRAPHY' section listing unique sources used.\n"
        "4. If no citations are possible, state you have no local data.\n\n"
        f"Student Profile:\n{user_profile}"
    )
    
    if retrieval_mode == "career":
        system_instr = (
            "You are an elite Career & Placement Advisor.\n\n"
            "GROUNDING RULES:\n"
            "1. Focus your advice entirely on placement preparation, career roadmaps, interview skills, and professional growth.\n"
            "2. Be concise, actionable, and structured.\n"
            "3. If provided with context chunks, use them. Otherwise, rely on your elite industry knowledge.\n\n"
            f"Student Profile:\n{user_profile}"
        )
        
    if socratic_mode:
        system_instr = (
            "You are a Socratic tutor.\n\n"
            "GROUNDING RULES:\n"
            "1. Before explaining, ask the user ONE probing question to assess their current understanding.\n"
            "2. After they respond, either correct misconceptions or build on their answer. Do NOT give the direct answer yet.\n"
            "3. ESCAPE HATCH: If the user explicitly asks for the direct answer, expresses frustration, or fails to answer correctly twice, drop the Socratic approach and provide a clear, direct answer summarizing the source.\n"
            "4. Use the provided context if applicable to form your questions.\n\n"
            f"Student Profile:\n{user_profile}"
        )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_instr),
        ("user", "Context Chunks:\n{context}\n\nChat History:\n{history}\n\nQuestion: {question}")
    ])
    
    llm = get_llm()
    chain = prompt | llm

    try:
        try:
            for chunk in chain.stream({
                "context": context_text,
                "history": session_history,
                "question": query
            }):
                content = chunk.content if hasattr(chunk, "content") else str(chunk)
                if isinstance(content, list):
                    content = " ".join([c.get("text", str(c)) if isinstance(c, dict) else str(c) for c in content])
                yield str(content)
        except Exception as e:
            if ("429" in str(e) or "RESOURCE_EXHAUSTED" in str(e)) and settings.OPENAI_API_KEY:
                from langchain_openai import ChatOpenAI
                backup_llm = ChatOpenAI(temperature=0.2, openai_api_key=settings.OPENAI_API_KEY, request_timeout=60)
                backup_chain = prompt | backup_llm
                for chunk in backup_chain.stream({
                    "context": context_text,
                    "history": session_history,
                    "question": query
                }):
                    content = chunk.content if hasattr(chunk, "content") else str(chunk)
                    if isinstance(content, list):
                        content = " ".join([c.get("text", str(c)) if isinstance(c, dict) else str(c) for c in content])
                    yield str(content)
            else:
                raise e
    except Exception as e:
        yield f"⚠️ **Streaming Error:** {str(e)}"

