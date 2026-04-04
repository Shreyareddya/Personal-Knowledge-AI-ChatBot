from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

# Force absolute path for SQLite to prevent "no such column" errors
engine = create_engine(
    "sqlite:///C:/Users/shrey/OneDrive/Desktop/Personal Knowledge AI/data/personal_kh.db", 
    connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
