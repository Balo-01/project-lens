from __future__ import annotations

from types import SimpleNamespace
from typing import Any


class DummyLogger:
    def __init__(self) -> None:
        self.infos: list[str] = []
        self.errors: list[str] = []
        self.warnings: list[tuple[Any, tuple[Any, ...]]] = []

        self.info_calls = self.infos
        self.error_calls = self.errors
        self.calls = self.warnings

    def info(self, message: str) -> None:
        self.infos.append(message)

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warning(self, msg: Any, *args: Any) -> None:
        self.warnings.append((msg, args))


class FakeQuery:
    def __init__(self, session: "FakeSession", model: Any) -> None:
        self.session = session
        self.model = model

    def filter(self, *args: Any) -> "FakeQuery":
        self.session.last_filter_args = args
        return self

    def first(self) -> Any:
        return self.session.query_result_first

    def all(self) -> list[Any]:
        return self.session.query_result_all

    def delete(self, synchronize_session: bool = False) -> int:
        self.session.delete_called = True
        self.session.delete_count += 1
        return 1

    def distinct(self) -> "FakeQuery":
        self.session.distinct_called = True
        return self

    def order_by(self, value: Any) -> "FakeQuery":
        self.session.order_by_called_with = value
        return self

    def limit(self, value: int) -> "FakeQuery":
        self.session.last_limit_value = value
        return self


class FakeSession:
    def __init__(self) -> None:
        self.added: list[Any] = []
        self.deleted: list[Any] = []
        self.committed = False
        self.rolled_back = False
        self.closed = False
        self.flushed = False

        self.query_result_first: Any = None
        self.query_result_all: list[Any] = []

        self.delete_called = False
        self.delete_count = 0

        self.raise_on_add: Exception | None = None
        self.raise_on_commit: Exception | None = None
        self.raise_on_query: Exception | None = None
        self.raise_on_flush: Exception | None = None

        self.last_query_model: Any = None
        self.last_filter_args: Any = None
        self.last_limit_value: int | None = None
        self.order_by_called_with: Any = None
        self.distinct_called = False

    def add(self, obj: Any) -> None:
        if self.raise_on_add:
            raise self.raise_on_add
        self.added.append(obj)

    def flush(self) -> None:
        if self.raise_on_flush:
            raise self.raise_on_flush
        self.flushed = True

    def commit(self) -> None:
        if self.raise_on_commit:
            raise self.raise_on_commit
        self.committed = True

    def rollback(self) -> None:
        self.rolled_back = True

    def close(self) -> None:
        self.closed = True

    def delete(self, obj: Any) -> None:
        self.deleted.append(obj)

    def query(self, model: Any) -> FakeQuery:
        if self.raise_on_query:
            raise self.raise_on_query
        self.last_query_model = model
        return FakeQuery(self, model)


class FakeEmbeddingsClient:
    def __init__(
        self,
        embedding: list[float] | None = None,
        exc: Exception | None = None,
    ) -> None:
        self.embedding = embedding or [0.1, 0.2, 0.3]
        self.exc = exc
        self.calls: list[dict[str, Any]] = []

    def create(self, input: str, model: str) -> SimpleNamespace:
        if self.exc:
            raise self.exc
        self.calls.append({"input": input, "model": model})
        return SimpleNamespace(data=[SimpleNamespace(embedding=self.embedding)])


class FakeOpenAIClient:
    def __init__(self, api_key: str, embeddings_client: FakeEmbeddingsClient) -> None:
        self.api_key = api_key
        self.embeddings = embeddings_client


class FakeField:
    def __init__(self, name: str) -> None:
        self.name = name

    def __eq__(self, other: Any) -> tuple[str, str, Any]:
        return "eq", self.name, other

    def __ne__(self, other: Any) -> tuple[str, str, Any]:
        return "ne", self.name, other

    def cosine_distance(self, query_embedding: list[float]) -> tuple[str, str, list[float]]:
        return "cosine_distance", self.name, query_embedding


class FakeDocumentEntity:
    id = FakeField("id")
    document_name = FakeField("document_name")
    embedding = FakeField("embedding")

    def __init__(
        self,
        document_name: str | None = None,
        content: str | None = None,
        meta: dict[str, Any] | None = None,
    ) -> None:
        self.document_name = document_name
        self.content = content
        self.meta = meta
        self.id = 123
        self.embedding = None