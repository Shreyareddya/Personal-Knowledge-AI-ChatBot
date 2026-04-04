from sqlalchemy import Column, Integer, String
from app.database.session import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String, nullable=True) # New: Security Hardening
    
    # Extended Scholar Profile
    subjects = Column(String, default="General Research")
    projects = Column(String, default="Antigravity Workspace")
    bio = Column(String, default="Elite Researcher")
    academic_level = Column(String, default="PhD Candidate")
    theme = Column(String, default="dark") # Phase 8: Persistent Themes
