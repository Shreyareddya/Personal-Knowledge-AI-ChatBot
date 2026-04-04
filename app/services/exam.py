from sqlalchemy.orm import Session
from app.services.retrieval import retrieve_advanced_context
from app.services.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate
import json

def predict_exam_questions(user_id: int, folder_id: int, topic: str = "General"):
    """
    Synthesizes vectors from a project folder into potential exam questions.
    Categorizes into 5-mark (Short/Conceptual) and 10-mark (Long/Synthesis) types.
    """
    # 1. Fetch deep context for the topic
    context_data = retrieve_advanced_context(topic, user_id, folder_id, top_k=10)
    
    if not context_data:
        return {"error": "Insufficient document context for exam prediction. Upload more papers!"}

    context_text = "\n\n".join([f"Source: {c['source']}\nContent: {c['content']}" for c in context_data])

    # 2. LLM Synthesis
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are an Elite Academic Examiner. Analyze the provided research context. "
            "Predict 5 potential examination questions: \n"
            "- Three 5-mark questions focusing on core concepts and definitions.\n"
            "- Two 10-mark questions requiring multi-hop reasoning and deep synthesis.\n"
            "For each question, provide a 'How to Answer' guide based strictly on the material. "
            "Return a JSON list: [{{'id': 1, 'marks': 5, 'question': '...', 'answer_guide': '...'}}]"
        ),
        ("user", "Research Context:\n{context}")
    ])
    
    llm = get_llm()
    try:
        resp = llm.invoke(prompt.format(context=context_text))
        content = resp.content if hasattr(resp, 'content') else str(resp)
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        questions = json.loads(content)
    except Exception as e:
        # Fallback if LLM fails
        questions = [
            {"id": 1, "marks": 5, "question": f"Summarize the key findings related to {topic}.", "answer_guide": "Refer to the introduction and conclusion sections of your documents."}
        ]

    return {"questions": questions}
