from __future__ import annotations

from types import SimpleNamespace

import pytest

import scripts.vector_store.document_repository as repo_module
from scripts.vector_store.document_repository import DocumentsRepository


class DummyLogger:
    def __init__(self):
        self.infos: list[str] = []
        self.errors: list[str] = []

    def info(self, message: str) -> None:
        self.infos.append(message)

    def error(self, message: str) -> None:
        self.errors.append(message)


class FakeSession:
    def __init__(self):
        self.added = []
        self.deleted = []
        self.committed = False
        self.rolled_back = False
        self.closed = False

        self.query_result_first = None
        self.query_result_all = []

        self.delete_called = False
        self.delete_count = 0

        self.raise_on_add = None
        self.raise_on_commit = None
        self.raise_on_query = None

        self.last_query_model = None
        self.last_filter_args = None
        self.last_limit_value = None
        self.order_by_called_with = None
        self.distinct_called = False

    def add(self, obj):
        if self.raise_on_add:
            raise self.raise_on_add
        self.added.append(obj)

    def commit(self):
        if self.raise_on_commit:
            raise self.raise_on_commit
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True

    def delete(self, obj):
        self.deleted.append(obj)

    def query(self, model):
        if self.raise_on_query:
            raise self.raise_on_query
        self.last_query_model = model
        return FakeQuery(self, model)


class FakeQuery:
    def __init__(self, session: FakeSession, model):
        self.session = session
        self.model = model

    def filter(self, *args):
        self.session.last_filter_args = args
        return self

    def first(self):
        return self.session.query_result_first

    def all(self):
        return self.session.query_result_all

    def delete(self, synchronize_session=False):
        self.session.delete_called = True
        self.session.delete_count += 1
        return 1

    def distinct(self):
        self.session.distinct_called = True
        return self

    def order_by(self, value):
        self.session.order_by_called_with = value
        return self

    def limit(self, value):
        self.session.last_limit_value = value
        return self


class FakeEmbeddingsClient:
    def __init__(self, embedding=None, exc=None):
        self.embedding = embedding or [0.1, 0.2, 0.3]
        self.exc = exc
        self.calls = []

    def create(self, input, model):
        if self.exc:
            raise self.exc
        self.calls.append({"input": input, "model": model})
        return SimpleNamespace(
            data=[SimpleNamespace(embedding=self.embedding)]
        )


class FakeOpenAIClient:
    def __init__(self, api_key, embeddings_client: FakeEmbeddingsClient):
        self.api_key = api_key
        self.embeddings = embeddings_client


class FakeField:
    def __init__(self, name: str):
        self.name = name

    def __eq__(self, other):
        return "eq", self.name, other

    def __ne__(self, other):
        return "ne", self.name, other

    def cosine_distance(self, query_embedding):
        return "cosine_distance", self.name, query_embedding


class FakeDocumentEntity:
    id = FakeField("id")
    document_name = FakeField("document_name")
    embedding = FakeField("embedding")

    def __init__(self, document_name=None, content=None, meta=None):
        self.document_name = document_name
        self.content = content
        self.meta = meta
        self.id = 123
        self.embedding = None


@pytest.fixture
def fake_session():
    return FakeSession()


@pytest.fixture
def info_logger():
    return DummyLogger()


@pytest.fixture
def error_logger():
    return DummyLogger()


@pytest.fixture
def embeddings_client():
    return FakeEmbeddingsClient()


@pytest.fixture
def repo(monkeypatch, fake_session, info_logger, error_logger, embeddings_client):
    def fake_get_session():
        return fake_session

    def fake_get_loggers(_config):
        return info_logger, error_logger

    def fake_load_dotenv():
        return None

    def fake_getenv(key):
        assert key == "OPENAI_API_KEY"
        return "fake-api-key"

    def fake_openai(api_key):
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


def make_document(
    doc_id=1,
    document_name="Test Doc",
    content="hello world",
    meta=None,
    embedding=None,
):
    return SimpleNamespace(
        id=doc_id,
        document_name=document_name,
        content=content,
        meta=meta or {"page": 1},
        embedding=embedding,
    )


def make_document_model(
    document_name: str = "Test Doc",
    content: str = "hello world",
    metadata: dict | None = None,
):
    return repo_module.DocumentModel(
        document_name=document_name,
        content=content,
        metadata=metadata or {"page": 1},
    )


def test_init_wires_dependencies(repo, fake_session, embeddings_client):
    assert repo._session is fake_session
    assert repo._client.api_key == "fake-api-key"
    assert repo._client.embeddings is embeddings_client


def test_add_document_success(repo, fake_session, info_logger):
    doc_model = make_document_model(
        document_name="Liverpool FC History",
        content="Some content",
        metadata={"chunk_id": 1},
    )

    result = repo.add_document(doc_model)

    assert result == 123
    assert len(fake_session.added) == 1
    assert fake_session.committed is True
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "Document added: Liverpool FC History"

    added_doc = fake_session.added[0]
    assert added_doc.document_name == "Liverpool FC History"
    assert added_doc.content == "Some content"
    assert added_doc.meta == {"chunk_id": 1}


def test_add_document_failure_rolls_back_and_returns_none(repo, fake_session, error_logger):
    fake_session.raise_on_add = RuntimeError("db add failed")

    result = repo.add_document(make_document_model())

    assert result is None
    assert fake_session.rolled_back is True
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error adding documents" in error_logger.errors[-1]


def test_get_document_found(repo, fake_session, info_logger):
    doc = make_document(doc_id=7, document_name="Liverpool FC History")
    fake_session.query_result_first = doc

    result = repo.get_document(7)

    assert result == doc
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "Document retrieved: Liverpool FC History"


def test_get_document_not_found(repo, fake_session, info_logger):
    fake_session.query_result_first = None

    result = repo.get_document(999)

    assert result is None
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "No document found with ID: 999"


def test_get_document_query_error(repo, fake_session, error_logger):
    fake_session.raise_on_query = RuntimeError("query failed")

    result = repo.get_document(1)

    assert result is None
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error retrieving document with ID 1" in error_logger.errors[-1]


def test_list_documents_success(repo, fake_session, info_logger):
    docs = [make_document(doc_id=1), make_document(doc_id=2)]
    fake_session.query_result_all = docs

    result = repo.list_documents()

    assert result == docs
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "2 documents retrieved."


def test_list_documents_error_returns_empty_list(repo, fake_session, error_logger):
    fake_session.raise_on_query = RuntimeError("list failed")

    result = repo.list_documents()

    assert result == []
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error listing documents" in error_logger.errors[-1]


def test_delete_document_success(repo, fake_session, info_logger):
    doc = make_document(doc_id=5, document_name="To Delete")
    fake_session.query_result_first = doc

    result = repo.delete_document(5)

    assert result is True
    assert fake_session.deleted == [doc]
    assert fake_session.committed is True
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "Document deleted: To Delete"


def test_delete_document_not_found(repo, fake_session, info_logger):
    fake_session.query_result_first = None

    result = repo.delete_document(5)

    assert result is False
    assert fake_session.deleted == []
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "No document found with ID: 5"


def test_delete_document_failure_rolls_back(repo, fake_session, error_logger):
    doc = make_document(doc_id=5, document_name="To Delete")
    fake_session.query_result_first = doc
    fake_session.raise_on_commit = RuntimeError("delete commit failed")

    result = repo.delete_document(5)

    assert result is False
    assert fake_session.rolled_back is True
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error deleting document with ID 5" in error_logger.errors[-1]


def test_add_embedding_success(repo, fake_session, info_logger):
    doc = make_document(doc_id=3, document_name="Embedded", embedding=None)
    fake_session.query_result_first = doc

    repo.add_embedding(3, [0.11, 0.22])

    assert doc.embedding == [0.11, 0.22]
    assert fake_session.committed is True
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "Embedding added for document: Embedded"


def test_add_embedding_document_not_found(repo, fake_session, info_logger):
    fake_session.query_result_first = None

    repo.add_embedding(3, [0.11, 0.22])

    assert fake_session.closed is True
    assert info_logger.infos[-1] == "No document found with ID: 3"


def test_add_embedding_failure_rolls_back(repo, fake_session, error_logger):
    doc = make_document(doc_id=3, document_name="Embedded")
    fake_session.query_result_first = doc
    fake_session.raise_on_commit = RuntimeError("embedding commit failed")

    repo.add_embedding(3, [0.11, 0.22])

    assert fake_session.rolled_back is True
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error adding embedding for document ID 3" in error_logger.errors[-1]


def test_document_exists_true(repo, fake_session, info_logger):
    fake_session.query_result_first = make_document(document_name="Doc A")

    result = repo.document_exists("Doc A")

    assert result is True
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "Checked existence for document: Doc A -> True"


def test_document_exists_false(repo, fake_session, info_logger):
    fake_session.query_result_first = None

    result = repo.document_exists("Doc A")

    assert result is False
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "Checked existence for document: Doc A -> False"


def test_document_exists_error_returns_false(repo, fake_session, error_logger):
    fake_session.raise_on_query = RuntimeError("exists failed")

    result = repo.document_exists("Doc A")

    assert result is False
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error checking existence for document Doc A" in error_logger.errors[-1]


def test_delete_all_by_document_name_success(repo, fake_session, info_logger):
    repo.delete_all_by_document_name("Doc A")

    assert fake_session.delete_called is True
    assert fake_session.delete_count == 1
    assert fake_session.committed is True
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "Deleted all chunks for document: Doc A"


def test_delete_all_by_document_name_failure_rolls_back(repo, fake_session, error_logger):
    fake_session.raise_on_commit = RuntimeError("bulk delete failed")

    repo.delete_all_by_document_name("Doc A")

    assert fake_session.rolled_back is True
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error deleting document Doc A" in error_logger.errors[-1]


def test_get_distinct_document_names_success(repo, fake_session):
    fake_session.query_result_all = [("Doc A",), ("Doc B",), ("Doc C",)]

    result = repo.get_distinct_document_names()

    assert result == ["Doc A", "Doc B", "Doc C"]


def test_get_distinct_document_names_error_returns_empty_list(repo, fake_session, error_logger):
    fake_session.raise_on_query = RuntimeError("distinct failed")

    result = repo.get_distinct_document_names()

    assert result == []
    assert error_logger.errors
    assert "Error fetching distinct document names" in error_logger.errors[-1]


def test_query_similar_data_success(repo, fake_session, embeddings_client, info_logger):
    docs = [
        make_document(doc_id=1, document_name="Doc 1"),
        make_document(doc_id=2, document_name="Doc 2"),
    ]
    fake_session.query_result_all = docs

    result = repo.query_similar_data("Who founded Liverpool FC?", top_k=2)

    assert result == docs
    assert embeddings_client.calls == [
        {"input": "Who founded Liverpool FC?", "model": "text-embedding-3-large"}
    ]
    assert fake_session.last_limit_value == 2
    assert fake_session.order_by_called_with == (
        "cosine_distance",
        "embedding",
        [0.1, 0.2, 0.3],
    )
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "2 similar documents retrieved for the query."


def test_query_similar_data_openai_failure_returns_empty_list(repo, fake_session, error_logger):
    repo._client.embeddings.exc = RuntimeError("embedding failed")

    result = repo.query_similar_data("question", top_k=5)

    assert result == []
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error querying similar data" in error_logger.errors[-1]