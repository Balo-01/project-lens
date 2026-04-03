import pytest

from scripts.vector_store.search import DocumentSearcher


class FakeChunk:
    def __init__(self, id, document_name, content, meta, embedding):
        self.id = id
        self.document_name = document_name
        self.content = content
        self.meta = meta
        self.embedding = embedding


class FakeLogger:
    def __init__(self):
        self.info_calls = list()
        self.error_calls = list()

    def info(self, message):
        self.info_calls.append(message)

    def error(self, message):
        self.error_calls.append(message)


class FakeEmbeddingsAPI:
    def __init__(self, embedding):
        self._embedding = embedding

    def create(self, input, model):
        class Response:
            class DataItem:
                def __init__(self, embedding):
                    self.embedding = embedding

            def __init__(self, embedding):
                self.data = [self.DataItem(embedding)]

        return Response(self._embedding)


class FakeClient:
    def __init__(self, embedding):
        self.embeddings = FakeEmbeddingsAPI(embedding)


class FakeRepository:
    def __init__(self, documents=None, query_embedding=None):
        self._documents = documents or []
        self._client = FakeClient(query_embedding or [1.0, 0.0, 0.0])

    def list_documents(self):
        return self._documents


@pytest.fixture()
def fake_chunks():
    return [
        FakeChunk(
            id=1,
            document_name="insurance_doc1.txt",
            content=(
                "The insurance policy covers damages caused by fire, theft, "
                "and natural disasters John Smith."
            ),
            meta={"page": 1},
            embedding=[1.0, 0.0, 0.0],
        ),
        FakeChunk(
            id=2,
            document_name="insurance_doc1.txt",
            content=(
                "Customers must pay their monthly premium before the coverage "
                "becomes active."
            ),
            meta={"page": 2},
            embedding=[0.0, 1.0, 0.0],
        ),
        FakeChunk(
            id=3,
            document_name="insurance_doc1.txt",
            content=(
                "The deductible is the amount you need to pay out of pocket "
                "before the insurer pays the remaining costs."
            ),
            meta={"page": 3},
            embedding=[0.8, 0.2, 0.0],
        )
    ]


@pytest.fixture
def fake_info_logger():
    return FakeLogger()


@pytest.fixture
def fake_error_logger():
    return FakeLogger()


@pytest.fixture
def patch_get_loggers(monkeypatch, fake_info_logger, fake_error_logger):
    monkeypatch.setattr(
        "scripts.vector_store.search.get_loggers",
        lambda _cfg: (fake_info_logger, fake_error_logger),
    )
    return fake_info_logger, fake_error_logger


def test_search_exact_returns_matches_with_highlight(
        fake_chunks, fake_error_logger, patch_get_loggers
):
    repo = FakeRepository(documents=fake_chunks)
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger

    results = searcher.search_exact("John Smith", max_results=5)

    assert len(results) == 1
    assert results[0]["chunk_id"] == 1
    assert results[0]["document_source"] == "insurance_doc1.txt"
    assert results[0]["chunk_metadata"] == {"page": 1}
    assert "<mark>John Smith</mark>" in results[0]["content"]
    assert results[0]["count"] == 1


def test_search_exact_is_case_insensitive(
        fake_chunks, fake_error_logger, patch_get_loggers
):
    repo = FakeRepository(documents=fake_chunks)
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger

    results = searcher.search_exact("john smith", max_results=5)

    assert len(results) == 1
    assert results[0]["chunk_id"] == 1
    assert "<mark>john smith</mark>" in results[0]["content"]


def test_search_exact_respects_max_results(fake_error_logger, patch_get_loggers):
    chunks = [
        FakeChunk(
            id=1,
            document_name="doc1.txt",
            content="test test test",
            meta={"page": 1},
            embedding=[1.0, 0.0],
        ),
        FakeChunk(
            id=2,
            document_name="doc2.txt",
            content="test test",
            meta={"page": 2},
            embedding=[0.0, 1.0],
        ),
        FakeChunk(
            id=3,
            document_name="doc3.txt",
            content="test",
            meta={"page": 3},
            embedding=[0.5, 0.5],
        ),
    ]
    repo = FakeRepository(documents=chunks)
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger

    results = searcher.search_exact("test", max_results=2)

    assert len(results) == 2
    assert results[0]["chunk_id"] == 1
    assert results[0]["count"] == 3
    assert results[1]["chunk_id"] == 2
    assert results[1]["count"] == 2


def test_search_exact_returns_empty_when_no_match(
        fake_chunks, fake_error_logger, patch_get_loggers
):
    repo = FakeRepository(documents=fake_chunks)
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger

    results = searcher.search_exact("nonexistent", max_results=5)

    assert results == []


def test_search_exact_returns_empty_on_exception(monkeypatch, fake_error_logger):
    repo = FakeRepository(documents=[])
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger

    monkeypatch.setattr(
        repo,
        "list_documents",
        lambda: (_ for _ in ()).throw(RuntimeError("db failed")),
    )

    results = searcher.search_exact("John", max_results=5)

    assert results == []
    assert len(fake_error_logger.error_calls) == 1
    assert "search_exact error: db failed" in fake_error_logger.error_calls[0]


def test_search_cosine_returns_sorted_results(fake_chunks, fake_error_logger):
    repo = FakeRepository(
        documents=fake_chunks,
        query_embedding=[1.0, 0.0, 0.0],
    )
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger

    results = searcher.search_cosine("insurance query", top_k=3)

    assert len(results) == 3
    assert results[0]["chunk_id"] == 1
    assert results[0]["document_source"] == "insurance_doc1.txt"
    assert results[0]["chunk_metadata"] == {"page": 1}
    assert results[0]["cosine_score"] == pytest.approx(1.0)


def test_search_cosine_respects_top_k(fake_chunks, fake_error_logger):
    repo = FakeRepository(
        documents=fake_chunks,
        query_embedding=[1.0, 0.0, 0.0],
    )
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger

    results = searcher.search_cosine("insurance query", top_k=2)

    assert len(results) == 2


def test_search_cosine_filters_out_invalid_embedding_lengths(fake_error_logger):
    chunks = [
        FakeChunk(
            id=1,
            document_name="doc1.txt",
            content="valid chunk",
            meta={"page": 1},
            embedding=[1.0, 0.0, 0.0],
        ),
        FakeChunk(
            id=2,
            document_name="doc2.txt",
            content="invalid chunk",
            meta={"page": 2},
            embedding=[1.0, 0.0],
        ),
    ]
    repo = FakeRepository(documents=chunks, query_embedding=[1.0, 0.0, 0.0])
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger

    results = searcher.search_cosine("insurance query", top_k=5)

    assert len(results) == 1
    assert results[0]["chunk_id"] == 1


def test_search_cosine_returns_empty_on_exception(
        monkeypatch, fake_chunks, fake_error_logger
):
    repo = FakeRepository(documents=fake_chunks, query_embedding=[1.0, 0.0, 0.0])
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger

    def fail_create(*args, **kwargs):
        raise RuntimeError("openai failed")

    monkeypatch.setattr(repo._client.embeddings, "create", fail_create)

    results = searcher.search_cosine("insurance query", top_k=5)

    assert results == []
    assert len(fake_error_logger.error_calls) == 1
    assert "search_cosine error: openai failed" in fake_error_logger.error_calls[0]
