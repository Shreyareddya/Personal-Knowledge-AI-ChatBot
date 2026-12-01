"""
LLM Service — Personal Knowledge AI
Supports: Gemini (primary via google-generativeai), OpenAI (v2 SDK), Mock fallback.
"""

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
    """Fallback when all real LLM providers fail."""
    def __init__(self):
        self.model_name = "mock"

    def invoke(self, messages: list) -> str:
        query = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        return f"[MOCK MODE] The AI provider is currently unavailable. Your query was: {query}"

    def stream(self, messages: list):
        text = self.invoke(messages)
        for word in text.split():
            yield word + " "


class GeminiLLM:
    """Direct Google Gemini SDK wrapper — bypasses LangChain for reliability."""
    def __init__(self, api_key: str, model: str = "gemini-2.0-flash"):
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        self.model_name = model
        self._genai = genai
        self._model = genai.GenerativeModel(model)
        print(f"[LLM] GeminiLLM initialized with model: {model}")

    def _to_gemini_parts(self, messages: list):
        """Convert OpenAI-style messages to Gemini format."""
        history = []
        system_text = ""

        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                system_text = content
            elif role == "user":
                history.append({"role": "user", "parts": [content]})
            elif role == "assistant":
                history.append({"role": "model", "parts": [content]})

        return system_text, history

    def invoke(self, messages: list) -> str:
        system_text, history = self._to_gemini_parts(messages)
        model = self._genai.GenerativeModel(
            self.model_name,
            system_instruction=system_text if system_text else None
        )
        # Get only the last user message content for single-turn
        last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        response = model.generate_content(last_user)
        return response.text

    def stream(self, messages: list):
        system_text, history = self._to_gemini_parts(messages)
        model = self._genai.GenerativeModel(
            self.model_name,
            system_instruction=system_text if system_text else None
        )
        last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        response = model.generate_content(last_user, stream=True)
        for chunk in response:
            text = chunk.text
            if text:
                yield text


class OpenAILLM:
    """Modern OpenAI SDK v1+ wrapper."""
    def __init__(self, api_key: str, model: str = "gpt-3.5-turbo"):
        from openai import OpenAI
        self.client = OpenAI(api_key=api_key, timeout=60)
        self.model = model
        print(f"[LLM] OpenAILLM initialized with model: {model}")

    def invoke(self, messages: list) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.2,
        )
        return response.choices[0].message.content

    def stream(self, messages: list):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.2,
            stream=True,
        )
        for chunk in response:
            delta = chunk.choices[0].delta
            if delta.content:
                yield delta.content


def get_llm():
    """Returns best available LLM based on .env config."""
    provider = settings.LLM_PROVIDER.lower()
    if settings.USE_LOCAL_LLM:
        provider = "local"

    if provider in _llm_cache:
        return _llm_cache[provider]

    llm = None

    if provider == "local":
        try:
            from langchain_community.llms import Ollama
            # Wrap Ollama in a compatible interface
            class OllamaWrapper:
                def __init__(self):
                    self._ollama = Ollama(model="phi")
                def invoke(self, messages):
                    prompt = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
                    return self._ollama.invoke(prompt)
                def stream(self, messages):
                    prompt = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
                    for chunk in self._ollama.stream(prompt):
                        yield chunk
            llm = OllamaWrapper()
        except Exception as e:
            print(f"[LLM] Ollama failed: {e}")
            llm = MockLLM()

    elif provider == "gemini":
        if settings.GOOGLE_API_KEY:
            try:
                llm = GeminiLLM(api_key=settings.GOOGLE_API_KEY, model="gemini-2.0-flash")
            except Exception as e:
                print(f"[LLM] Gemini init failed: {e}")
                llm = MockLLM()
        else:
            print("[LLM] No GOOGLE_API_KEY set, falling back to Mock")
            llm = MockLLM()

    elif provider == "anthropic":
        if settings.ANTHROPIC_API_KEY:
            try:
                from langchain_anthropic import ChatAnthropic
                class AnthropicWrapper:
                    def __init__(self):
                        self._client = ChatAnthropic(
                            model="claude-3-haiku-20240307",
                            anthropic_api_key=settings.ANTHROPIC_API_KEY
                        )
                    def invoke(self, messages):
                        from langchain_core.messages import HumanMessage, SystemMessage
                        lc_msgs = []
                        for m in messages:
                            if m["role"] == "system":
                                lc_msgs.append(SystemMessage(content=m["content"]))
                            elif m["role"] == "user":
                                lc_msgs.append(HumanMessage(content=m["content"]))
                        resp = self._client.invoke(lc_msgs)
                        return resp.content
                    def stream(self, messages):
                        from langchain_core.messages import HumanMessage, SystemMessage
                        lc_msgs = []
                        for m in messages:
                            if m["role"] == "system":
                                lc_msgs.append(SystemMessage(content=m["content"]))
                            elif m["role"] == "user":
                                lc_msgs.append(HumanMessage(content=m["content"]))
                        for chunk in self._client.stream(lc_msgs):
                            yield chunk.content
                llm = AnthropicWrapper()
            except Exception as e:
                print(f"[LLM] Anthropic init failed: {e}")
                llm = MockLLM()
        else:
            llm = MockLLM()

    else:
        # Default: OpenAI
        if settings.OPENAI_API_KEY:
            try:
                llm = OpenAILLM(api_key=settings.OPENAI_API_KEY, model="gpt-3.5-turbo")
            except Exception as e:
                print(f"[LLM] OpenAI init failed: {e}, trying Gemini fallback")
                if settings.GOOGLE_API_KEY:
                    try:
                        llm = GeminiLLM(api_key=settings.GOOGLE_API_KEY, model="gemini-2.0-flash")
                    except Exception as e2:
                        print(f"[LLM] Gemini fallback also failed: {e2}")
                        llm = MockLLM()
                else:
                    llm = MockLLM()
        elif settings.GOOGLE_API_KEY:
            print("[LLM] No OpenAI key, using Gemini")
            try:
                llm = GeminiLLM(api_key=settings.GOOGLE_API_KEY, model="gemini-2.0-flash")
            except Exception as e:
                print(f"[LLM] Gemini fallback failed: {e}")
                llm = MockLLM()
        else:
            llm = MockLLM()

    _llm_cache[provider] = llm
    return llm


def _build_messages(
    query: str,
    context_text: str,
    session_history: str,
    user_profile: str,
    retrieval_mode: str,
    socratic_mode: bool
) -> list:
    """Build OpenAI-style message list for all LLM backends."""
    if retrieval_mode == "career":
        system_instr = (
            "You are an elite Career & Placement Advisor.\n\n"
            "GROUNDING RULES:\n"
            "1. Focus your advice entirely on placement preparation, career roadmaps, interview skills, and professional growth.\n"
            "2. Be concise, actionable, and structured.\n"
            "3. If provided with context chunks, use them. Otherwise, rely on your elite industry knowledge.\n\n"
            f"Student Profile:\n{user_profile}"
        )
    elif socratic_mode:
        system_instr = (
            "You are a Socratic tutor.\n\n"
            "GROUNDING RULES:\n"
            "1. Before explaining, ask the user ONE probing question to assess their current understanding.\n"
            "2. After they respond, either correct misconceptions or build on their answer. Do NOT give the direct answer yet.\n"
            "3. ESCAPE HATCH: If the user explicitly asks for the direct answer, provide a clear, direct answer.\n"
            "4. Use the provided context if applicable to form your questions.\n\n"
            f"Student Profile:\n{user_profile}"
        )
    else:
        system_instr = (
            "You are PK-AI, an intelligent Personal Knowledge Assistant.\n\n"
            "GROUNDING RULES:\n"
            "1. Use the provided [n] context chunks to answer.\n"
            "2. Cite your sources using [n] within your answer where applicable.\n"
            "3. If context is available, end with a '### Sources' section listing unique sources used.\n"
            "4. If no relevant context found, answer from general knowledge but be transparent about it.\n\n"
            f"Student Profile:\n{user_profile}"
        )

    user_content = f"Context:\n{context_text}\n\nConversation History:\n{session_history}\n\nQuestion: {query}"

    return [
        {"role": "system", "content": system_instr},
        {"role": "user", "content": user_content}
    ]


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
    from app.services.retrieval import retrieve_advanced_context
    context_text = ""

    if retrieval_mode != "overall":
        context_data = retrieve_advanced_context(
            query, user_id, folder_id,
            mode=retrieval_mode, subject=subject, document_name=document_name
        )
        if not context_data:
            context_text = "No relevant documents found in your knowledge base."
        else:
            chunks = [f"[{i+1}] (Source: {item['source']}) {item['content']}" for i, item in enumerate(context_data)]
            context_text = "\n\n".join(chunks)
    else:
        context_text = "General Knowledge Mode — no specific documents are being referenced."

    messages = _build_messages(query, context_text, session_history, user_profile, retrieval_mode, socratic_mode)

    llm = get_llm()
    try:
        return llm.invoke(messages)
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
    Generator: yields sources dict first, then text chunks.
    """
    from app.services.retrieval import retrieve_advanced_context
    context_text = ""
    sources_metadata = []

    if retrieval_mode != "overall":
        context_data = retrieve_advanced_context(
            query, user_id, folder_id,
            mode=retrieval_mode, subject=subject, document_name=document_name
        )
        if not context_data:
            context_text = "No relevant documents found in your knowledge base. Answer from general knowledge if appropriate."
        else:
            chunks = []
            for i, item in enumerate(context_data):
                chunks.append(f"[{i+1}] (Source: {item['source']}) {item['content']}")
                sources_metadata.append({
                    "source": item["source"],
                    "confidence": item.get("confidence", "Medium"),
                    "score": item.get("score", 0),
                    "content": item["content"][:300]
                })
            context_text = "\n\n".join(chunks)
    else:
        context_text = "General Knowledge Mode — no specific documents are being referenced."

    # Always yield sources first (even if empty)
    yield {"sources": sources_metadata}

    messages = _build_messages(query, context_text, session_history, user_profile, retrieval_mode, socratic_mode)

    llm = get_llm()
    try:
        for chunk in llm.stream(messages):
            if chunk:
                yield str(chunk)
    except Exception as e:
        # Try Gemini as emergency fallback
        if settings.GOOGLE_API_KEY and not isinstance(llm, GeminiLLM):
            try:
                print(f"[LLM] Primary failed, trying Gemini emergency fallback: {e}")
                fallback = GeminiLLM(api_key=settings.GOOGLE_API_KEY, model="gemini-2.0-flash")
                for chunk in fallback.stream(messages):
                    if chunk:
                        yield str(chunk)
                return
            except Exception as e2:
                yield f"⚠️ **Both LLM providers failed.**\n\nPrimary error: {str(e)}\nFallback error: {str(e2)}"
        else:
            yield f"⚠️ **Streaming Error:** {str(e)}"
