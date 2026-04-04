from app.services.retrieval import retrieve_advanced_context
from app.services.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate
import json
import re


def generate_quiz(topic: str, user_id: int, folder_id: int, num_questions: int = 5) -> list[dict]:
    """
    Elite quiz generation using Hybrid Retrieval & LLM Synthesis.
    Generates academic multiple-choice questions grounded in the top hybrid shards.
    """
    # Use Phase 2 Advanced Retrieval
    context_data = retrieve_advanced_context(
        topic, 
        user_id, 
        folder_id, 
        mode="folder" if folder_id else "project",
        top_k=8 # Larger context for better synthesis
    )
    
    if not context_data:
        return [{
            "question": "Not enough local data to generate a specialized quiz on this topic. Please ingest more documents first.",
            "options": ["—", "—", "—", "—"],
            "answer": "—"
        }]

    chunks = []
    for i, item in enumerate(context_data):
        chunks.append(f"[Shard {i+1}] (Confidence: {item['confidence']}) {item['content']}")
    context_text = "\n\n".join(chunks)

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are an Elite Academic Quiz Generator. "
            "You will be provided with context shards from a personal knowledge base. "
            "Your task is to generate {num_questions} challenging Multiple-Choice Questions (MCQs). "
            "Focus on synthesizing information across multiple shards where possible. "
            "Return ONLY a valid JSON array. Each object must have: "
            "\"question\", \"options\" (array of 4), \"answer\" (must match one option exactly), \"explanation\" (brief reasoning)."
        ),
        (
            "user",
            "Context Shards:\n{context}\n\nTopic: {topic}\n\nQuestions Required: {num_questions}"
        )
    ])

    llm = get_llm()
    chain = prompt | llm

    response = chain.invoke({
        "context": context_text,
        "topic": topic,
        "num_questions": num_questions
    })

    raw = response.content if hasattr(response, "content") else str(response)
    raw = re.sub(r"```(?:json)?", "", raw).strip().strip("`").strip()

    try:
        quiz = json.loads(raw)
        if isinstance(quiz, list):
            return quiz
    except json.JSONDecodeError:
        print("DEBUG: Quiz JSON Parse failed", raw)
        pass

    return [{
        "question": "Autonomous synthesis failed to format correctly. Try a more specific topic.",
        "options": ["—", "—", "—", "—"],
        "answer": "—"
    }]
