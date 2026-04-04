from app.database.session import engine, Base

from app.models.user import User
from app.models.folder import Folder
from app.models.memory import ChatSession, ChatMessage
from app.models.graph import ConceptNode, ConceptEdge
from app.services.contradiction import DetectedContradiction

def init_db():
    Base.metadata.create_all(bind=engine)

if __name__ == "__main__":
    print("Creating database tables...")
    init_db()
    print("Database tables created successfully!")
