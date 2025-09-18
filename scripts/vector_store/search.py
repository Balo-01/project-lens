from scripts.vector_store.document_repository import DocumentsRepository
import json
import re
import numpy as np
from openai import OpenAI


class DocumentSearcher:

    def __init__(self, repository: DocumentsRepository):
        self.repository = repository


    def search_exact(self, query: str, max_results: int) -> list:

        all_chunks = self.repository.list_documents()
        matches = []
        for chunk in all_chunks:
            chunk_text = chunk.content
            count = len(re.findall(re.escape(query), chunk_text, flags=re.IGNORECASE))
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


    def search_cosine(self, query: str, top_k: int, max_results: int) -> list:

        similar_chunks = self.repository.query_similar_data(query, top_k=top_k)
        results = []
        for chunk in similar_chunks:
            results.append({
                "chunk_id": chunk.id,
                "document_source": chunk.document_name,
                "chunk_metadata": {
                    "page": chunk.meta.get("page")  
                },
                "content": chunk.content,
                "cosine_score": getattr(chunk, "score", None)
            })
        return results[:max_results]


    def search_euclidean(self, query: str, max_results: int) -> list:

        client = OpenAI()
        response = client.embeddings.create(
            input=query,
            model="text-embedding-3-large"
        )
        query_embedding = np.array(response.data[0].embedding)

        all_chunks = self.repository.list_documents()
        results = []
        for chunk in all_chunks:
            chunk_embedding = np.array(chunk.embedding)
            if chunk_embedding is not None and len(chunk_embedding) == len(query_embedding):
                distance = np.linalg.norm(query_embedding - chunk_embedding)
                results.append({
                    "chunk_id": chunk.id,
                    "document_source": chunk.document_name,
                    "chunk_metadata": {
                        "page": chunk.meta.get("page")
                    },
                    "content": chunk.content,
                    "euclidean_score": distance
                })

        results.sort(key=lambda x: x["score"])
        return results[:max_results]
    

    def search_dot_product(self, query: str, max_results: int) -> list:
        client = OpenAI()
        response = client.embeddings.create(
            input=query,
            model="text-embedding-3-large"
        )
        query_embedding = np.array(response.data[0].embedding)

        all_chunks = self.repository.list_documents()
        results = []
        for chunk in all_chunks:
            chunk_embedding = np.array(chunk.embedding)
            if chunk_embedding is not None and len(chunk_embedding) == len(query_embedding):
                dot = np.dot(query_embedding, chunk_embedding)
                results.append({
                    "chunk_id": chunk.id,
                    "document_source": chunk.document_name,
                    "chunk_metadata": {
                        "page": chunk.meta.get("page")
                    },
                    "content": chunk.content,
                    "dot_score": dot
                })
        results.sort(key=lambda x: x["dot_score"], reverse=True)
        return results[:max_results]