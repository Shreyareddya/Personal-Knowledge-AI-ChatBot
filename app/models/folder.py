from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database.session import Base

class Folder(Base):
    __tablename__ = "folders"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(String)
    module = Column(String, default="project") # 'project', 'subject', 'career'
    user_id = Column(Integer, ForeignKey("users.id"))

    user = relationship("User")
