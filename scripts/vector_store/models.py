from pydantic import BaseModel
from typing import Optional, Dict, Any


class DocumentModel(BaseModel):
    document_name: str
    content: str
    metadata: Optional[Dict[str, Any]]
