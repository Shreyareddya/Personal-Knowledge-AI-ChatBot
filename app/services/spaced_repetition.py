"""
Spaced Repetition Service
Auto-generates flashcards from chat sessions and documents.
Uses SM-2 algorithm to schedule reviews for optimal retention.
Stores flashcards in SQLite with next_review dates.
"""

import json
import datetime
import math
from sqlalchemy import Column, Integer, String, Text, Float
from sqlalchemy.orm import Session
from app.database.session import Base, engine
from app.services.llm import get_llm
from langchain_core.prompts import ChatPromptTemplate


# ─── Flashcard Model ──────────────────────────────────────────────────────────

class Flashcard(Base):
    __tablename__ = "flashcards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    folder_id = Column(Integer, index=True)
    question = Column(Text)
    answer = Column(Text)
    source = Column(String, default="session")  # "session" or "document"
    
    # SM-2 Algorithm fields
    easiness = Column(Float, default=2.5)
    interval = Column(Integer, default=1)       # days until next review
    repetitions = Column(Integer, default=0)
    next_review = Column(String, default=lambda: datetime.datetime.utcnow().isoformat())
    created_at = Column(String, default=lambda: datetime.datetime.utcnow().isoformat())


# Ensure table exists
try:
    Base.metadata.create_all(bind=engine, tables=[Flashcard.__table__])
except Exception:
    pass


# ─── SM-2 Algorithm ──────────────────────────────────────────────────────────

def sm2_update(card: Flashcard, quality: int):
    """
    Updates a flashcard using the SM-2 spaced repetition algorithm.
    quality: 0-5 (0=blackout, 5=perfect recall)
    """
    if quality < 0:
        quality = 0
    if quality > 5:
        quality = 5
    
    # Update easiness factor
    card.easiness = max(1.3, card.easiness + 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    
    if quality < 3:
        # Failed: reset
        card.repetitions = 0
        card.interval = 1
    else:
        if card.repetitions == 0:
            card.interval = 1
        elif card.repetitions == 1:
            card.interval = 6
        else:
            card.interval = int(math.ceil(card.interval * card.easiness))
        card.repetitions += 1
    
    card.next_review = (datetime.datetime.utcnow() + datetime.timedelta(days=card.interval)).isoformat()


# ─── Flashcard Generation ────────────────────────────────────────────────────

FLASHCARD_PROMPT = """You are an expert educator creating spaced repetition flashcards.

From the following text (either a chat session or document content), generate {num_cards} high-quality flashcards.

Return ONLY valid JSON array:
[
  {{"question": "What is...", "answer": "..."}},
  ...
]

Rules:
- Questions should test understanding, not just recall
- Answers should be concise but complete (2-4 sentences max)
- Cover the most important concepts
- Avoid trivial or obvious questions

Text:
{text}
"""


def generate_flashcards_from_text(
    text: str,
    user_id: int,
    folder_id: int,
    source: str,
    num_cards: int,
    db: Session
) -> list:
    """Generates flashcards from text using LLM and stores them in the DB."""
    llm = get_llm()
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a precise JSON-only flashcard generator."),
        ("user", FLASHCARD_PROMPT)
    ])
    chain = prompt | llm

    try:
        response = chain.invoke({"text": text[:5000], "num_cards": num_cards})
        content = response.content if hasattr(response, "content") else str(response)

        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].strip()

        cards_data = json.loads(content)
        if not isinstance(cards_data, list):
            cards_data = []
    except Exception as e:
        print(f"[SpacedRep] Flashcard generation failed: {e}")
        return []

    created = []
    for card in cards_data:
        fc = Flashcard(
            user_id=user_id,
            folder_id=folder_id,
            question=card.get("question", ""),
            answer=card.get("answer", ""),
            source=source
        )
        db.add(fc)
        created.append({"question": fc.question, "answer": fc.answer})
    
    db.commit()
    return created


def get_due_flashcards(user_id: int, folder_id: int, db: Session, limit: int = 10) -> list:
    """Returns flashcards that are due for review (next_review <= now)."""
    now = datetime.datetime.utcnow().isoformat()
    cards = db.query(Flashcard).filter(
        Flashcard.user_id == user_id,
        Flashcard.folder_id == folder_id,
        Flashcard.next_review <= now
    ).limit(limit).all()

    return [
        {
            "id": c.id,
            "question": c.question,
            "answer": c.answer,
            "source": c.source,
            "repetitions": c.repetitions,
            "interval": c.interval,
            "next_review": c.next_review
        }
        for c in cards
    ]


def get_all_flashcards(user_id: int, folder_id: int, db: Session) -> list:
    """Returns all flashcards for a folder."""
    cards = db.query(Flashcard).filter(
        Flashcard.user_id == user_id,
        Flashcard.folder_id == folder_id
    ).all()

    return [
        {
            "id": c.id,
            "question": c.question,
            "answer": c.answer,
            "source": c.source,
            "repetitions": c.repetitions,
            "interval": c.interval,
            "next_review": c.next_review
        }
        for c in cards
    ]


def review_flashcard(card_id: int, quality: int, db: Session) -> dict:
    """Reviews a flashcard with a quality score (0-5) and updates SM-2 scheduling."""
    card = db.query(Flashcard).filter(Flashcard.id == card_id).first()
    if not card:
        return {"error": "Flashcard not found"}
    
    sm2_update(card, quality)
    db.commit()

    return {
        "id": card.id,
        "next_review": card.next_review,
        "interval": card.interval,
        "easiness": card.easiness,
        "repetitions": card.repetitions
    }
