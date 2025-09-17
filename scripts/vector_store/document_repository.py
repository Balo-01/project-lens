from scripts.vector_store.database import Database
from scripts.vector_store.document import Document
from utils.logging_setup import get_loggers
from config.config import LoggerConfig
from document import Document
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

    def get_document(self, doc_id: int) -> Document | None:
        document = None

        try:
            document = self._session.query(Document).filter(Document.id == doc_id).first()

            if document:
                self._logger_info.info(f'Document retrieved: {document.document_name}')
            else:
                self._logger_info.info(f'No document found with ID: {doc_id}')
        except Exception as e:
            self._logger_error.error(f'Error retrieving document with ID {doc_id}: {e}')
        finally:
            self._session.close()

        return document


    def list_documents(self) -> list[Document]:
        documents = []

        try:
            documents = self._session.query(Document).all()
            self._logger_info.info(f'{len(documents)} documents retrieved.')
        except Exception as e:
            self._logger_error.error(f'Error listing documents: {e}')
        finally:
            self._session.close()

        return documents


    def delete_document(self, doc_id: int) -> bool:
        success = False

        try:
            document = self._session.query(Document).filter(Document.id == doc_id).first()
            if document:
                self._session.delete(document)
                self._session.commit()
                self._logger_info.info(f'Document deleted: {document.document_name}')
                success = True
            else:
                self._logger_info.info(f'No document found with ID: {doc_id}')
        except Exception as e:
            self._session.rollback()
            self._logger_error.error(f'Error deleting document with ID {doc_id}: {e}')
        finally:
            self._session.close()

        return success
