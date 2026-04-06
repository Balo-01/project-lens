from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

import scripts.vector_store.document_repository as repo_module
from scripts.vector_store.document_repository import DocumentsRepository
from utils.usage.usage_calculator import UsageCalculator


# =========================================================
# Generic loggers
# =========================================================

class DummyLogger:
    def __init__(self) -> None:
        self.infos = []
        self.errors = []
        self.warnings = []

        self.info_calls = self.infos
        self.error_calls = self.errors
        self.calls = self.warnings

    def info(self, message: str) -> None:
        self.infos.append(message)

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warning(self, msg, *args) -> None:
        self.warnings.append((msg, args))


@pytest.fixture
def info_logger() -> DummyLogger:
    return DummyLogger()


@pytest.fixture
def error_logger() -> DummyLogger:
    return DummyLogger()


@pytest.fixture
def usage_dummy_logger() -> DummyLogger:
    return DummyLogger()


@pytest.fixture
def fake_info_logger_search() -> DummyLogger:
    return DummyLogger()


@pytest.fixture
def fake_error_logger_search() -> DummyLogger:
    return DummyLogger()


# =========================================================
# Repository fakes
# =========================================================

class FakeQuery:
    def __init__(self, session: FakeSession, model: Any):
        self.session = session
        self.model = model

    def filter(self, *args: Any) -> FakeQuery:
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

    def distinct(self) -> FakeQuery:
        self.session.distinct_called = True
        return self

    def order_by(self, value: Any) -> FakeQuery:
        self.session.order_by_called_with = value
        return self

    def limit(self, value: int) -> FakeQuery:
        self.session.last_limit_value = value
        return self


class FakeSession:
    def __init__(self) -> None:
        self.added: list[Any] = []
        self.deleted: list[Any] = []
        self.committed = False
        self.rolled_back = False
        self.closed = False

        self.query_result_first: Any = None
        self.query_result_all: list[Any] = []

        self.delete_called = False
        self.delete_count = 0

        self.raise_on_add: Exception | None = None
        self.raise_on_commit: Exception | None = None
        self.raise_on_query: Exception | None = None

        self.last_query_model: Any = None
        self.last_filter_args: Any = None
        self.last_limit_value: int | None = None
        self.order_by_called_with: Any = None
        self.distinct_called = False

    def add(self, obj: Any) -> None:
        if self.raise_on_add:
            raise self.raise_on_add
        self.added.append(obj)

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
    def __init__(self, embedding: list[float] | None = None, exc: Exception | None = None):
        self.embedding = embedding or [0.1, 0.2, 0.3]
        self.exc = exc
        self.calls: list[dict[str, Any]] = []

    def create(self, input: str, model: str) -> SimpleNamespace:
        if self.exc:
            raise self.exc
        self.calls.append({"input": input, "model": model})
        return SimpleNamespace(data=[SimpleNamespace(embedding=self.embedding)])


class FakeOpenAIClient:
    def __init__(self, api_key: str, embeddings_client: FakeEmbeddingsClient):
        self.api_key = api_key
        self.embeddings = embeddings_client


class FakeField:
    def __init__(self, name: str):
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

    def __init__(self, document_name: str | None = None, content: str | None = None, meta: dict | None = None):
        self.document_name = document_name
        self.content = content
        self.meta = meta
        self.id = 123
        self.embedding = None


@pytest.fixture
def fake_session() -> FakeSession:
    return FakeSession()


@pytest.fixture
def embeddings_client() -> FakeEmbeddingsClient:
    return FakeEmbeddingsClient()


@pytest.fixture
def repo(
        monkeypatch: pytest.MonkeyPatch,
        fake_session: FakeSession,
        info_logger: DummyLogger,
        error_logger: DummyLogger,
        embeddings_client: FakeEmbeddingsClient,
) -> DocumentsRepository:
    def fake_get_session() -> FakeSession:
        return fake_session

    def fake_get_loggers(_config: Any) -> tuple[DummyLogger, DummyLogger]:
        return info_logger, error_logger

    def fake_load_dotenv() -> None:
        return None

    def fake_getenv(key: str) -> str:
        assert key == "OPENAI_API_KEY"
        return "fake-api-key"

    def fake_openai(api_key: str) -> FakeOpenAIClient:
        return FakeOpenAIClient(api_key=api_key, embeddings_client=embeddings_client)

    class FakeLoggerConfig:
        pass

    monkeypatch.setattr(repo_module.Database, "get_session", fake_get_session)
    monkeypatch.setattr(repo_module, "get_loggers", fake_get_loggers)
    monkeypatch.setattr(repo_module, "load_dotenv", fake_load_dotenv)
    monkeypatch.setattr(repo_module.os, "getenv", fake_getenv)
    monkeypatch.setattr(repo_module, "OpenAI", fake_openai)
    monkeypatch.setattr(repo_module, "LoggerConfig", FakeLoggerConfig)
    monkeypatch.setattr(repo_module, "Document", FakeDocumentEntity)

    return DocumentsRepository()


@pytest.fixture
def make_document():
    def _make_document(
            doc_id: int = 1,
            document_name: str = "Test Doc",
            content: str = "hello world",
            meta: dict | None = None,
            embedding: list[float] | None = None,
    ) -> SimpleNamespace:
        return SimpleNamespace(
            id=doc_id,
            document_name=document_name,
            content=content,
            meta=meta or {"page": 1},
            embedding=embedding,
        )

    return _make_document


@pytest.fixture
def make_document_model():
    def _make_document_model(
            document_name: str = "Test Doc",
            content: str = "hello world",
            metadata: dict | None = None,
    ):
        return repo_module.DocumentModel(
            document_name=document_name,
            content=content,
            metadata=metadata or {"page": 1},
        )

    return _make_document_model


# =========================================================
# Searcher fakes
# =========================================================

class FakeSearchChunk:
    def __init__(self, id: int, document_name: str, content: str, meta: dict, embedding: list[float]):
        self.id = id
        self.document_name = document_name
        self.content = content
        self.meta = meta
        self.embedding = embedding


class FakeSearchEmbeddingsAPI:
    def __init__(self, embedding: list[float]):
        self._embedding = embedding

    def create(self, input: str, model: str):
        class Response:
            class DataItem:
                def __init__(self, embedding: list[float]):
                    self.embedding = embedding

            def __init__(self, embedding: list[float]):
                self.data = [self.DataItem(embedding)]

        return Response(self._embedding)


class FakeSearchClient:
    def __init__(self, embedding: list[float]):
        self.embeddings = FakeSearchEmbeddingsAPI(embedding)


class FakeSearchRepository:
    def __init__(self, documents: list[Any] | None = None, query_embedding: list[float] | None = None):
        self._documents = documents or []
        self._client = FakeSearchClient(query_embedding or [1.0, 0.0, 0.0])

    def list_documents(self) -> list[Any]:
        return self._documents


@pytest.fixture
def make_search_chunk():
    def _make_search_chunk(
            id: int = 1,
            document_name: str = "doc.txt",
            content: str = "content",
            meta: dict | None = None,
            embedding: list[float] | None = None,
    ) -> FakeSearchChunk:
        return FakeSearchChunk(
            id=id,
            document_name=document_name,
            content=content,
            meta=meta or {"page": 1},
            embedding=embedding or [1.0, 0.0, 0.0],
        )

    return _make_search_chunk


@pytest.fixture
def fake_chunks(make_search_chunk):
    return [
        make_search_chunk(
            id=1,
            document_name="insurance_doc1.txt",
            content=(
                "The insurance policy covers damages caused by fire, theft, "
                "and natural disasters John Smith."
            ),
            meta={"page": 1},
            embedding=[1.0, 0.0, 0.0],
        ),
        make_search_chunk(
            id=2,
            document_name="insurance_doc1.txt",
            content=(
                "Customers must pay their monthly premium before the coverage "
                "becomes active."
            ),
            meta={"page": 2},
            embedding=[0.0, 1.0, 0.0],
        ),
        make_search_chunk(
            id=3,
            document_name="insurance_doc1.txt",
            content=(
                "The deductible is the amount you need to pay out of pocket "
                "before the insurer pays the remaining costs."
            ),
            meta={"page": 3},
            embedding=[0.8, 0.2, 0.0],
        ),
    ]


@pytest.fixture
def make_search_repo():
    def _make_search_repo(
            documents: list[Any] | None = None,
            query_embedding: list[float] | None = None,
    ) -> FakeSearchRepository:
        return FakeSearchRepository(
            documents=documents,
            query_embedding=query_embedding,
        )

    return _make_search_repo


@pytest.fixture
def patched_search_loggers(
        monkeypatch: pytest.MonkeyPatch,
        fake_info_logger_search: DummyLogger,
        fake_error_logger_search: DummyLogger,
):
    monkeypatch.setattr(
        "scripts.vector_store.search.get_loggers",
        lambda _cfg: (fake_info_logger_search, fake_error_logger_search),
    )
    return fake_info_logger_search, fake_error_logger_search


@pytest.fixture
def calculator() -> UsageCalculator:
    return UsageCalculator()


@pytest.fixture
def message() -> list[dict[str, str]]:
    return [{"content": "Hello world!", "name": "user"}]


@pytest.fixture
def fake_encoding():
    class FakeEncoding:
        def encode(self, text: str) -> list[str]:
            return text.split()

    return FakeEncoding()
