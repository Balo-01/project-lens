import pytest

from scripts.vector_store.search import DocumentSearcher


def test_search_exact_returns_matches_with_highlight(
        fake_chunks,
        fake_error_logger_search,
        patched_search_loggers,
        make_search_repo,
):
    repo = make_search_repo(documents=fake_chunks)
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger_search

    results = searcher.search_exact("John Smith", max_results=5)

    assert len(results) == 1
    assert results[0]["chunk_id"] == 1
    assert results[0]["document_source"] == "insurance_doc1.txt"
    assert results[0]["chunk_metadata"] == {"page": 1}
    assert "<mark>John Smith</mark>" in results[0]["content"]
    assert results[0]["count"] == 1


def test_search_exact_is_case_insensitive(
        fake_chunks,
        fake_error_logger_search,
        patched_search_loggers,
        make_search_repo,
):
    repo = make_search_repo(documents=fake_chunks)
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger_search

    results = searcher.search_exact("john smith", max_results=5)

    assert len(results) == 1
    assert results[0]["chunk_id"] == 1
    assert "<mark>john smith</mark>" in results[0]["content"]


def test_search_exact_respects_max_results(
        fake_error_logger_search,
        patched_search_loggers,
        make_search_repo,
        make_search_chunk,
):
    chunks = [
        make_search_chunk(
            id=1,
            document_name="doc1.txt",
            content="test test test",
            meta={"page": 1},
            embedding=[1.0, 0.0],
        ),
        make_search_chunk(
            id=2,
            document_name="doc2.txt",
            content="test test",
            meta={"page": 2},
            embedding=[0.0, 1.0],
        ),
        make_search_chunk(
            id=3,
            document_name="doc3.txt",
            content="test",
            meta={"page": 3},
            embedding=[0.5, 0.5],
        ),
    ]

    repo = make_search_repo(documents=chunks)
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger_search

    results = searcher.search_exact("test", max_results=2)

    assert len(results) == 2
    assert results[0]["chunk_id"] == 1
    assert results[0]["count"] == 3
    assert results[1]["chunk_id"] == 2
    assert results[1]["count"] == 2


def test_search_exact_returns_empty_when_no_match(
        fake_chunks,
        fake_error_logger_search,
        patched_search_loggers,
        make_search_repo,
):
    repo = make_search_repo(documents=fake_chunks)
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger_search

    results = searcher.search_exact("nonexistent", max_results=5)

    assert results == []


def test_search_exact_returns_empty_on_exception(
        monkeypatch,
        fake_error_logger_search,
        patched_search_loggers,
        make_search_repo,
):
    repo = make_search_repo(documents=[])
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger_search

    monkeypatch.setattr(
        repo,
        "list_documents",
        lambda: (_ for _ in ()).throw(TypeError("db failed")),  # was RuntimeError
    )

    results = searcher.search_exact("John", max_results=5)

    assert results == []
    assert len(fake_error_logger_search.error_calls) == 1
    assert "search_exact type/value error: db failed" in fake_error_logger_search.error_calls[0]



def test_search_cosine_returns_sorted_results(
        fake_chunks,
        fake_error_logger_search,
        patched_search_loggers,
        make_search_repo,
        monkeypatch,  # add
):
    repo = make_search_repo(
        documents=fake_chunks,
        query_embedding=[1.0, 0.0, 0.0],
    )
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger_search

    monkeypatch.setattr(
        "scripts.vector_store.search.llm_service.embed_text",
        lambda _query: repo.query_embedding,
    )

    results = searcher.search_cosine("insurance query", top_k=3)

    assert len(results) == 3
    assert results[0]["chunk_id"] == 1
    assert results[0]["document_source"] == "insurance_doc1.txt"
    assert results[0]["chunk_metadata"] == {"page": 1}
    assert results[0]["cosine_score"] == pytest.approx(1.0)


def test_search_cosine_respects_top_k(
        fake_chunks,
        fake_error_logger_search,
        patched_search_loggers,
        make_search_repo,
        monkeypatch,
):
    repo = make_search_repo(
        documents=fake_chunks,
        query_embedding=[1.0, 0.0, 0.0],
    )
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger_search

    monkeypatch.setattr(
        "scripts.vector_store.search.llm_service.embed_text",
        lambda _query: repo.query_embedding,
    )

    results = searcher.search_cosine("insurance query", top_k=2)

    assert len(results) == 2



def test_search_cosine_filters_out_invalid_embedding_lengths(
        fake_error_logger_search,
        patched_search_loggers,
        make_search_repo,
        make_search_chunk,
        monkeypatch
):
    chunks = [
        make_search_chunk(
            id=1,
            document_name="doc1.txt",
            content="valid chunk",
            meta={"page": 1},
            embedding=[1.0, 0.0, 0.0],
        ),
        make_search_chunk(
            id=2,
            document_name="doc2.txt",
            content="invalid chunk",
            meta={"page": 2},
            embedding=[1.0, 0.0],
        ),
    ]

    repo = make_search_repo(
        documents=chunks,
        query_embedding=[1.0, 0.0, 0.0],
    )
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger_search

    monkeypatch.setattr(
        "scripts.vector_store.search.llm_service.embed_text",
        lambda _query: repo.query_embedding,
    )

    results = searcher.search_cosine("insurance query", top_k=5)

    assert len(results) == 1
    assert results[0]["chunk_id"] == 1


def test_search_cosine_returns_empty_on_exception(
        monkeypatch,
        fake_chunks,
        fake_error_logger_search,
        patched_search_loggers,
        make_search_repo,
):
    repo = make_search_repo(
        documents=fake_chunks,
        query_embedding=[1.0, 0.0, 0.0],
    )
    searcher = DocumentSearcher(repo)
    searcher.logger_error = fake_error_logger_search

    def fail_embed(_query: str):
        raise TypeError("openai failed")

    monkeypatch.setattr(
        "scripts.vector_store.search.llm_service.embed_text",
        fail_embed,
    )

    results = searcher.search_cosine("insurance query", top_k=5)

    assert results == []
    assert len(fake_error_logger_search.error_calls) == 1
    assert "search_cosine type/value error: openai failed" in fake_error_logger_search.error_calls[0]


