from scripts.vector_store.document_repository import DocumentsRepository
import re
import numpy as np
from config.config import LoggerConfig
import logging
from config.config import ModelConfig


class DocumentSearcher:
    """
    Provides methods for searching documents using exact match and
    semantic similarity.
    """

    def __init__(self, repository: DocumentsRepository):
        """
        Args:
            repository (DocumentsRepository):
            The repository instance for document access.

        Initializes the DocumentSearcher with a document repository and an
        error logger.
        """
        self.repository = repository
        self.logger_error = logging.getLogger(LoggerConfig.LOG_NAME_ERROR)

    def search_exact(self, query: str, max_results: int) -> list:
        """
        Args:
            query (str): The search string to look for in document content.
            max_results (int): The maximum number of results to return.

        Returns:
            list: List of matching chunks with metadata and highlighted
            content.

        Searches for exact (case-insensitive) matches of the query string
        in the content of all documents.
        Returns up to max_results chunks, sorted by the number of matches,
        with the query highlighted in the content.
        Logs any errors encountered during execution.
        """
        try:
            all_chunks = self.repository.list_documents()
            matches = []
            for chunk in all_chunks:
                chunk_text = chunk.content
                count = len(re.findall(
                    re.escape(query),
                    chunk_text,
                    flags=re.IGNORECASE
                ))
                if count > 0:
                    matches.append({
                        "chunk_id": chunk.id,
                        "document_source": chunk.document_name,
                        "chunk_metadata": {
                            "page": chunk.meta.get("page")
                        },
                        "content": chunk_text,
                        "count": count
                    })
            matches.sort(key=lambda x: x["count"], reverse=True)
            top_matches = matches[:max_results]
            for match in top_matches:
                match["content"] = re.sub(
                    re.escape(query),
                    f"<mark>{query}</mark>",
                    match["content"],
                    flags=re.IGNORECASE
                )
            return top_matches
        except Exception as e:
            self.logger_error.error(f"search_exact error: {e}")
            return []

    def search_cosine(self, query: str, top_k: int) -> list:
        """
        Args:
            query (str): The search string to embed and compare semantically.
            top_k (int): The maximum number of top results to return based on
            cosine similarity.

        Returns:
            list: List of chunks sorted by cosine similarity score.

        Calculates the cosine similarity between the query embedding and each
        document chunk embedding.
        Returns up to top_k most similar chunks, sorted by similarity
        (closest to 1).
        Logs any errors encountered during execution.
        """
        try:
            response = self.repository._client.embeddings.create(
                input=query,
                model=ModelConfig.EMBEDDING_MODEL
            )
            query_embedding = np.array(response.data[0].embedding)

            all_chunks = self.repository.list_documents()
            results = []
            for chunk in all_chunks:
                chunk_embedding = np.array(chunk.embedding)
                if (
                    chunk_embedding is not None
                    and len(chunk_embedding) == len(query_embedding)
                ):
                    cosine_sim = (
                        np.dot(query_embedding, chunk_embedding)
                        / (
                            np.linalg.norm(query_embedding)
                            * np.linalg.norm(chunk_embedding)
                        )
                    )
                else:
                    cosine_sim = None
                results.append({
                    "chunk_id": chunk.id,
                    "document_source": chunk.document_name,
                    "chunk_metadata": {
                        "page": chunk.meta.get("page")
                    },
                    "content": chunk.content,
                    "cosine_score": cosine_sim
                })

            results = [r for r in results if r["cosine_score"] is not None]
            results.sort(key=lambda x: x["cosine_score"], reverse=True)
            return results[:top_k]
        except Exception as e:
            self.logger_error.error(f"search_cosine error: {e}")
            return []
