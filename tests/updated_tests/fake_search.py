from __future__ import annotations

from typing import Any


class FakeSearchChunk:
    def __init__(
        self,
        id: int,
        document_name: str,
        content: str,
        meta: dict[str, Any],
        embedding: list[float],
    ) -> None:
        self.id = id
        self.document_name = document_name
        self.content = content
        self.meta = meta
        self.embedding = embedding


class FakeSearchEmbeddingsAPI:
    def __init__(self, embedding: list[float]) -> None:
        self._embedding = embedding

    def create(self, input: str, model: str):
        class Response:
            class DataItem:
                def __init__(self, embedding: list[float]) -> None:
                    self.embedding = embedding

            def __init__(self, embedding: list[float]) -> None:
                self.data = [self.DataItem(embedding)]

        return Response(self._embedding)


class FakeSearchClient:
    def __init__(self, embedding: list[float]) -> None:
        self.embeddings = FakeSearchEmbeddingsAPI(embedding)


class FakeSearchRepository:
    def __init__(
        self,
        documents: list[Any] | None = None,
        query_embedding: list[float] | None = None,
    ) -> None:
        self._documents = documents or []
        self.query_embedding = query_embedding or [1.0, 0.0, 0.0]
        self._client = FakeSearchClient(self.query_embedding)

    def list_documents(self) -> list[Any]:
        return self._documents
