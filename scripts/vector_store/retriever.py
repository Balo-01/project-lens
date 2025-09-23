from scripts.vector_store.search import DocumentSearcher, EntityProcessor
from scripts.vector_store.document_repository import DocumentsRepository


def retrieve_context(user_input: str, top_k: int = 5) -> list[str]:
    """_summary_
    Retrieves relevant document chunks using semantic similarity after applying NER.

    The input question is first processed using a Named Entity Recognition pipeline to
    identify and optionally mask entities. Then, a cosine similarity search is performed
    to find the most semantically relevant chunks.

    Args:
        user_input (str): The user's query or message.
        top_k (int, optional): Number of chunks to retrieve. Defaults to 5.

    Returns:
        list[str]: List of retrieved context chunks.
    """
    processor = EntityProcessor()
    ner_result = processor.retrieve_and_mask_entities(user_input)  # save_entities=True by default
    masked_input = ner_result["masked_text"]

    searcher = DocumentSearcher(DocumentsRepository())
    results = searcher.search_cosine(masked_input, top_k)

    print("🔎 NER masked input:", masked_input)
    print("📌 Detected entities:")
    for e in ner_result["entities"]:
        print(f" - {e['text']} ({e['type']})")

    return [r["content"] for r in results]
