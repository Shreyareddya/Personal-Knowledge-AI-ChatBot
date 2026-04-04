from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.memory import ChatMessage, ChatSession
from app.services.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate
from datetime import datetime, timedelta
import json

def get_activity_stats(user_id: int, db: Session):
    """Returns engagement metrics for the Activity Dashboard."""
    # Get sessions for user
    sessions = db.query(ChatSession).filter(ChatSession.user_id == user_id).all()
    session_ids = [s.id for s in sessions]
    
    if not session_ids:
        return {"queries_per_day": [], "total_queries": 0}

    # Group queries by day
    # Note: SQLite date() function for simple aggregation
    activity = db.query(
        func.date(ChatMessage.created_at).label("day"),
        func.count(ChatMessage.id).label("count")
    ).filter(
        ChatMessage.session_id.in_(session_ids),
        ChatMessage.role == "user"
    ).group_by("day").all()

    return {
        "queries_per_day": [{"day": a.day, "count": a.count} for a in activity],
        "total_queries": sum([a.count for a in activity]),
        "active_days": len(activity)
    }

def get_performance_stats(user_id: int, db: Session):
    """
    Performs 'Pedagogical Analysis' to map Mastery vs. Weakness.
    Returns: Mastery percentages per topic and flagged weak areas.
    """
    sessions = db.query(ChatSession).filter(ChatSession.user_id == user_id).all()
    session_ids = [s.id for s in sessions]
    
    if not session_ids:
        return {"mastery": [], "weak_areas": []}

    # Fetch last 30 user queries
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id.in_(session_ids),
        ChatMessage.role == "user"
    ).order_by(ChatMessage.created_at.desc()).limit(30).all()

    if not messages:
        return {"mastery": [], "weak_areas": []}

    queries = [m.content for m in messages]
    
    # Use LLM to categorize queries into themes
    prompt = ChatPromptTemplate.from_messages([
        ("system", "Analyze the list of student queries. Categorize them into 3-5 distinct academic topics. " 
                   "For each topic, estimate the 'Confidence Level' (0-100) based on how frequently the same topic is asked (Higher frequency = Lower confidence = Weak Area). "
                   "Return a JSON list: [{{'topic': '...', 'mastery': 80, 'frequency': 5}}]"),
        ("user", "Queries:\n{queries}")
    ])
    
    llm = get_llm()
    try:
        resp = llm.invoke(prompt.format(queries="\n".join(queries)))
        # Extract JSON from potential markdown code blocks
        content = resp.content if hasattr(resp, 'content') else str(resp)
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        data = json.loads(content)
    except:
        # Fallback if LLM fails or returns non-JSON
        data = [{"topic": "General Research", "mastery": 70, "frequency": len(queries)}]

    # Identify Weak Areas (Mastery < 50 or Frequency > 5)
    weak_areas = [d for d in data if d['mastery'] < 50 or d['frequency'] > 5]
    
    return {
        "performance": data,
        "weak_areas": weak_areas,
        "revision_suggested": len(weak_areas) > 0
    }
