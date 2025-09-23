from scripts.vector_store.search import DocumentSearcher
from scripts.vector_store.document_repository import DocumentsRepository


def retrieve_context(user_input: str, top_k: int = 5) -> list[str]:
    """_summary_
    Retrieves relevant document chunks based on both semantic similarity and exact match.

    Performs a hybrid search using cosine similarity (embeddings) and case-insensitive exact matching
    to fetch the most relevant text chunks for a given user query. Results are deduplicated based on
    chunk ID, and the top-k combined chunks are returned as plain text for prompt injection.

    Args:
        user_input (str): The user's query or message.
        top_k (int, optional): Number of chunks to retrieve from each strategy. Defaults to 5.

    Returns:
        list[str]: List of retrieved context chunks.
    """
    searcher = DocumentSearcher(DocumentsRepository())
    results_cosine = searcher.search_cosine(user_input, top_k)
    results_exact = searcher.search_exact(user_input, max_results=top_k)
    all_chunks = results_cosine + results_exact

    ## chunk prioritization to be done
    ## NER part to be added/discussed

    unique_ids = set()
    combined = []
    for r in all_chunks:
        if r["chunk_id"] not in unique_ids:
            combined.append(r)
            unique_ids.add(r["chunk_id"])
        if len(combined) >= 2 * top_k:
            break

    return [r["content"] for r in combined]
