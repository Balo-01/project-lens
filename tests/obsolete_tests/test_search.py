# Test script for DocumentSearcher functionality

import sys
from pathlib import Path
from warnings import deprecated

PROJECT_ROOT = Path(__file__).resolve().parents[1]  # tests/test_search.py -> repo root
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))  # make project imports work from any cwd

from scripts.vector_store.database import Database
from scripts.vector_store.document_repository import DocumentsRepository
from scripts.vector_store.search import DocumentSearcher
from scripts.vector_store.document import Document
from openai import OpenAI

client: OpenAI | None = None


def setup_openai_client() -> None:
    global client
    if client is None:
        client = OpenAI()


def _require_client() -> OpenAI:
    if client is None:
        raise RuntimeError("OpenAI client is not initialized. Call setup_openai_client() first.")
    return client


@deprecated("This function is for testing purposes only and may be removed in future versions.")
def embedding(text: str):
    """
    Generate an embedding for the given text using OpenAI.
    Args:
        text (str): The input text to embed.
    Returns:
        list: The embedding vector.
    """
    response = _require_client().embeddings.create(
        model="text-embedding-3-large",
        input=text
    )
    return response.data[0].embedding

@deprecated("This function is for testing purposes only and may be removed in future versions.")
def main():
    """
    Main test function for search_exact and search_cosine.
    Inserts test documents and prints search results.
    """
    setup_openai_client()
    repo = DocumentsRepository()
    searcher = DocumentSearcher(repo)


    chunks = [
        {
            "id": 1,
            "document_name": "insurance_doc1.txt",
            "content": "The insurance policy covers damages caused by fire, theft, and natural disasters John Smith.",
            "meta": {"extra_info": "coverage", "page": 1},
            "embedding": embedding("The insurance policy covers damages caused by fire, theft, and natural disasters John Smith.")
        },
        {
            "id": 2,
            "document_name": "insurance_doc1.txt",
            "content": "Customers must pay their monthly premium before the coverage becomes active.",
            "meta": {"extra_info": "premium", "page": 2},
            "embedding": embedding("Customers must pay their monthly premium before the coverage becomes active.")
        },
        {
            "id": 3,
            "document_name": "insurance_doc1.txt",
            "content": "The deductible is the amount you need to pay out of pocket before the insurer pays the remaining costs.",
            "meta": {"extra_info": "deductible", "page": 3},
            "embedding": embedding("The deductible is the amount you need to pay out of pocket before the insurer pays the remaining costs.")
        },
        {
            "id": 4,
            "document_name": "insurance_doc2.txt",
            "content": "Life insurance provides financial support to the beneficiary in case of the policyholder's death.",
            "meta": {"extra_info": "life", "page": 1},
            "embedding": embedding("Life insurance provides financial support to the beneficiary in case of the policyholder's death.")
        },
        {
            "id": 5,
            "document_name": "insurance_doc2.txt",
            "content": "Health insurance often covers doctor visits, hospitalization, and prescription drugs.",
            "meta": {"extra_info": "health", "page": 2},
            "embedding": embedding("Health insurance often covers doctor visits, hospitalization, and prescription drugs.")
        }
    ]

    session = Database.get_session()
    try:
        for chunk in chunks:
            doc = Document(
                id=chunk["id"],
                document_name=chunk["document_name"],
                content=chunk["content"],
                meta=chunk["meta"],
                embedding=chunk["embedding"]
            )
            session.add(doc)
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
    print("Documents added.")

    query_exact = "John Smith"
    print("\n--- Results search_exact ---")
    exact_results = searcher.search_exact(query_exact, max_results=5)
    for res in exact_results:
        print(f"ID: {res.get('chunk_id', 'N/A')}")
        print(f"Document: {res['document_source']}")
        print(f"Chunk metadata: {res['chunk_metadata']}")
        print(f"Content: {res['content']}")
        print(f"Count: {res['count']}")
        print("---")

    query_cosine = "costs you pay before insurance coverage starts"
    print("\n--- Results search_cosine ---")
    cosine_results = searcher.search_cosine(query_cosine, top_k=5)
    for res in cosine_results:
        print(f"ID: {res.get('chunk_id', 'N/A')}")
        print(f"Document: {res['document_source']}")
        print(f"Chunk metadata: {res['chunk_metadata']}")
        print(f"Content: {res['content']}")
        print(f"Cosine Score: {res.get('cosine_score', 'N/A')}")
        print("---")

if __name__== "__main__":
    main()
