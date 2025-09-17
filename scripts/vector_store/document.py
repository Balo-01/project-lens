from sqlalchemy import Column, Integer, Text, JSON, DateTime, func
from sqlalchemy.orm import declarative_base
from pgvector.sqlalchemy import Vector


Base = declarative_base()


class Document(Base):
    """
        SQLAlchemy model for storing documents data.
    """
    __tablename__ = 'documents'

    id = Column(Integer, primary_key=True, index=True)
    document_name = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    meta = Column("metadata", JSON, nullable=True)
    embedding = Column(Vector(3072), nullable=True)
    created_at = Column(DateTime, server_default=func.now())