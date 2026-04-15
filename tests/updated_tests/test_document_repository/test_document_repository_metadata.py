from sqlalchemy.exc import SQLAlchemyError


def test_document_exists_true(repo, fake_session, info_logger, make_document):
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
    fake_session.raise_on_query = SQLAlchemyError("exists failed")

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
    fake_session.raise_on_commit = SQLAlchemyError("bulk delete failed")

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
    fake_session.raise_on_query = SQLAlchemyError("distinct failed")

    result = repo.get_distinct_document_names()

    assert result == []
    assert error_logger.errors
    assert "Error fetching distinct document names" in error_logger.errors[-1]
