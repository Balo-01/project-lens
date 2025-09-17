from pydantic import BaseModel
from typing import Optional, Dict, Any


class DocumentModel(BaseModel):
    """
    Pydantic model for a document to be stored in the database.
    """
    document_name: str
    content: str
    metadata: Optional[Dict[str, Any]]
