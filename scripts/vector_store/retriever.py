from scripts.vector_store.search import DocumentSearcher
from scripts.vector_store.document_repository import DocumentsRepository

def retrieve_context(user_input: str, top_k: int = 5) -> list[str]:
    searcher = DocumentSearcher(DocumentsRepository())
    results = searcher.search_cosine(user_input, top_k)
    return [r["content"] for r in results]
