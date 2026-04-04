from sqlalchemy.orm import Session
from app.models.memory import ChatMessage, ChatSession
from app.services.retrieval import retrieve_advanced_context
from app.services.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate

def generate_insights(user_id: int, db: Session):
    """
    Performs Global Knowledge Mapping:
    1. Analyzes recent user questions for thematic interest.
    2. Performs 'Ghost Retrieval' on those themes to map document coverage.
    3. Identifies 'Weak Areas' (unanswered questions or poor doc coverage).
    """
    sessions = db.query(ChatSession).filter(ChatSession.user_id == user_id).all()
    if not sessions:
        return "Not enough data yet. Add some documents and start a conversation!"
        
    session_ids = [s.id for s in sessions]
    user_messages = db.query(ChatMessage).filter(
        ChatMessage.session_id.in_(session_ids), 
        ChatMessage.role == "user"
    ).limit(10).all()
    
    questions = [msg.content for msg in user_messages]
    
    if len(questions) < 2:
        return "Keep interacting! I need a few more questions to map your knowledge landscape."
        
    # Phase 2: Knowledge Mapping (Ghost Retrieval)
    # We take the most frequent question topic and see what we actually have in docs
    top_query = questions[-1]
    context_data = retrieve_advanced_context(top_query, user_id, top_k=5)
    
    context_summary = "No documents found for top query."
    if context_data:
        context_summary = "\n".join([f"- {c['source']}: {c['content'][:100]}..." for c in context_data])

    prompt = ChatPromptTemplate.from_messages([
        (
            "system", 
            "You are an Elite Academic Insight Engine. "
            "Analyze the student's recent questions and the actual knowledge coverage found in their library. "
            "Identify: \n"
            "1. THEMATIC CENTER: What is the core focus of their study?\n"
            "2. KNOWLEDGE GAPS: What are they asking that isn't well-covered in their docs?\n"
            "3. ACTIONABLE NEXT STEPS: What should they research or ingest next?\n"
            "Format as a clean Markdown report with emojis."
        ),
        (
            "user", 
            "Recent Questions:\n{questions}\n\nTop Knowledge Coverage:\n{coverage}"
        )
    ])
    
    llm = get_llm()
    chain = prompt | llm
    
    response = chain.invoke({
        "questions": "\n".join(questions),
        "coverage": context_summary
    })
    return response.content if hasattr(response, "content") else str(response)
