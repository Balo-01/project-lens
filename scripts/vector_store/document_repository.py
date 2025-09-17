from scripts.vector_store.database import Database
from scripts.vector_store.document import Document
from utils.logging_setup import get_loggers
from config.config import LoggerConfig
from models import DocumentModel


class DocumentsRepository:
    def __init__(self):
        self._session = Database.get_session()
        self._logger_info, self._logger_error = get_loggers(LoggerConfig())

    def add_document(self, doc: DocumentModel):
        try:
            document = Document(
                document_name=doc.document_name,
                content=doc.content,
                meta=doc.metadata
            )

            self._session.add(document)
            self._session.commit()

            self._logger_info.info(f'Document added: {doc.document_name}')
        except Exception as e:
            self._session.rollback()
            self._logger_error.error(f'Error adding documents: {e}')
        finally:
            self._session.close()