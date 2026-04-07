from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Callable

import pytest

import scripts.vector_store.document_repository as repo_module
from scripts.vector_store.document_repository import DocumentsRepository
from utils.usage.usage_calculator import UsageCalculator

from tests.updated_tests.fake_repository import (
    DummyLogger,
    FakeDocumentEntity,
    FakeEmbeddingsClient,
    FakeOpenAIClient,
    FakeSession,
)
from tests.updated_tests.fake_search import (
    FakeSearchChunk,
    FakeSearchRepository,
)


@pytest.fixture
def info_logger() -> DummyLogger:
    return DummyLogger()


@pytest.fixture
def error_logger() -> DummyLogger:
    return DummyLogger()


@pytest.fixture
def fake_info_logger_search() -> DummyLogger:
    return DummyLogger()


@pytest.fixture
def fake_error_logger_search() -> DummyLogger:
    return DummyLogger()


@pytest.fixture
def usage_dummy_logger() -> DummyLogger:
    return DummyLogger()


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
def make_document() -> Callable[..., SimpleNamespace]:
    def _make_document(
        doc_id: int = 1,
        document_name: str = "Test Doc",
        content: str = "hello world",
        meta: dict[str, Any] | None = None,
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
def make_document_model() -> Callable[..., Any]:
    def _make_document_model(
        document_name: str = "Test Doc",
        content: str = "hello world",
        metadata: dict[str, Any] | None = None,
    ) -> Any:
        return repo_module.DocumentModel(
            document_name=document_name,
            content=content,
            metadata=metadata or {"page": 1},
        )

    return _make_document_model


@pytest.fixture
def make_search_chunk() -> Callable[..., FakeSearchChunk]:
    def _make_search_chunk(
        id: int = 1,
        document_name: str = "doc.txt",
        content: str = "content",
        meta: dict[str, Any] | None = None,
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
def fake_chunks(make_search_chunk: Callable[..., FakeSearchChunk]) -> list[FakeSearchChunk]:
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
def make_search_repo() -> Callable[..., FakeSearchRepository]:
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
) -> tuple[DummyLogger, DummyLogger]:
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