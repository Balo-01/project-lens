from sqlalchemy.exc import SQLAlchemyError


def test_add_document_success(repo, fake_session, info_logger, make_document_model):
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


def test_add_document_failure_rolls_back_and_returns_none(
    repo, fake_session, error_logger, make_document_model
):
    fake_session.raise_on_add = SQLAlchemyError("db add failed")

    result = repo.add_document(make_document_model())

    assert result is None
    assert fake_session.rolled_back is True
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error adding documents" in error_logger.errors[-1]


def test_get_document_found(repo, fake_session, info_logger, make_document):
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
    fake_session.raise_on_query = SQLAlchemyError("query failed")

    result = repo.get_document(1)

    assert result is None
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error retrieving document with ID 1" in error_logger.errors[-1]


def test_list_documents_success(repo, fake_session, info_logger, make_document):
    docs = [make_document(doc_id=1), make_document(doc_id=2)]
    fake_session.query_result_all = docs

    result = repo.list_documents()

    assert result == docs
    assert fake_session.closed is True
    assert info_logger.infos[-1] == "2 documents retrieved."


def test_list_documents_error_returns_empty_list(repo, fake_session, error_logger):
    fake_session.raise_on_query = SQLAlchemyError("list failed")

    result = repo.list_documents()

    assert result == []
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error listing documents" in error_logger.errors[-1]


def test_delete_document_success(repo, fake_session, info_logger, make_document):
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


def test_delete_document_failure_rolls_back(repo, fake_session, error_logger, make_document):
    doc = make_document(doc_id=5, document_name="To Delete")
    fake_session.query_result_first = doc
    fake_session.raise_on_commit = SQLAlchemyError("delete commit failed")

    result = repo.delete_document(5)

    assert result is False
    assert fake_session.rolled_back is True
    assert fake_session.closed is True
    assert error_logger.errors
    assert "Error deleting document with ID 5" in error_logger.errors[-1]