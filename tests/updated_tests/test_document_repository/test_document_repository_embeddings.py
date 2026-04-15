from sqlalchemy.exc import SQLAlchemyError


def test_add_embedding_success(repo, fake_session, info_logger, make_document):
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


def test_add_embedding_failure_rolls_back(repo, fake_session, error_logger, make_document):
    doc = make_document(doc_id=3, document_name="Embedded")
    fake_session.query_result_first = doc
    fake_session.raise_on_commit = SQLAlchemyError("embedding commit failed")

    repo.add_embedding(3, [0.11, 0.22])

    assert fake_session.rolled_back is True
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error adding embedding for document ID 3" in error_logger.errors[-1]


def test_query_similar_data_success(repo, fake_session, embeddings_client, info_logger, make_document):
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
    repo._client.embeddings.exc = TypeError("embedding failed")

    result = repo.query_similar_data("question", top_k=5)

    assert result == []
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Unexpected embedding response shape/type while querying similar data" in error_logger.errors[-1]
