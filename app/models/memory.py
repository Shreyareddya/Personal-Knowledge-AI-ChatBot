from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.database.session import Base
import datetime

class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=True)
    title = Column(String, default="New Conversation")
    created_at = Column(String, default=lambda: datetime.datetime.utcnow().isoformat())

    user = relationship("User")
    folder = relationship("Folder")
    messages = relationship("ChatMessage", back_populates="session")

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"))
    role = Column(String) 
    content = Column(Text)
    created_at = Column(String, default=lambda: datetime.datetime.utcnow().isoformat())

    session = relationship("ChatSession", back_populates="messages")
