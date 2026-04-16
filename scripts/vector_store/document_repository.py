from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


from scripts.vector_store.database import Database
from utils.logging_setup import get_loggers
from config.config import LoggerConfig
from scripts.vector_store.document import Document
from scripts.vector_store.models import DocumentModel
from services.llm_service import llm_service
import openai
class DocumentsRepository:

    def __init__(self):
        """
        Initialize the DocumentsRepository with a database session, loggers.
        """
        self._logger_info, self._logger_error = get_loggers(LoggerConfig())

    def add_document(self, doc: DocumentModel, session: Session | None = None) -> int | None:
        """
        Add a new document to the database.

        Args:
            doc (DocumentModel): The document model containing document data.

        Returns:
            int | None: The ID of the inserted document, or None if insertion failed.
        """
        document_id = None
        owns_session = session is None
        session = session or Database.get_session()
        try:
            document = Document(
                document_name=doc.document_name,
                content=doc.content,
                meta=doc.metadata
            )

            session.add(document)
            session.flush()
            if owns_session:
                session.commit()
            document_id = document.id

            self._logger_info.info(f'Document added: {doc.document_name}')
        except SQLAlchemyError as e:
            if owns_session:
                session.rollback()
            self._logger_error.error(f'Error adding documents: {e}')
        finally:
            if owns_session:
                session.close()

        return document_id

    def get_document(self, doc_id: int, session: Session | None = None) -> Document | None:
        """
        Retrieve a document by its ID.

        Args:
            doc_id (int): The ID of the document to retrieve.

        Returns:
            Document | None: The retrieved document or None if not found.
        """
        document = None
        owns_session = session is None
        session = session or Database.get_session()

        try:
            document = session.query(Document).filter(Document.id == doc_id).first()

            if document:
                self._logger_info.info(f'Document retrieved: {document.document_name}')
            else:
                self._logger_info.info(f'No document found with ID: {doc_id}')
        except SQLAlchemyError as e:
            self._logger_error.error(f'Error retrieving document with ID {doc_id}: {e}')
        finally:
            if owns_session:
                session.close()

        return document

    def list_documents(self, session: Session | None = None) -> list[Document]:
        """
        List all documents in the database.

        Returns:
            list[Document]: A list of all documents.
        """
        documents = []
        owns_session = session is None
        session = session or Database.get_session()

        try:
            documents = session.query(Document).all()
            self._logger_info.info(f'{len(documents)} documents retrieved.')
        except SQLAlchemyError as e:
            self._logger_error.error(f'Error listing documents: {e}')
        finally:
            if owns_session:
                session.close()

        return documents

    def delete_document(self, doc_id: int, session: Session | None = None) -> bool:
        """
        Delete a document by its ID.

        Args:
            doc_id (int): The ID of the document to delete.

        Returns:
            bool: True if the document was deleted, False otherwise.
        """
        success = False
        owns_session = session is None
        session = session or Database.get_session()

        try:
            document = session.query(Document).filter(Document.id == doc_id).first()
            if document:
                session.delete(document)
                if owns_session:
                    session.commit()
                self._logger_info.info(f'Document deleted: {document.document_name}')
                success = True
            else:
                self._logger_info.info(f'No document found with ID: {doc_id}')
        except SQLAlchemyError as e:
            if owns_session:
                session.rollback()
            self._logger_error.error(f'Error deleting document with ID {doc_id}: {e}')
        finally:
            if owns_session:
                session.close()

        return success

    def add_embedding(self, doc_id: int, embedding: list[float], session: Session | None = None) -> None:
        """
        Add an embedding to a document.

        Args:
            doc_id (int): The ID of the document.
            embedding (list[float]): The embedding vector to add.
        """
        owns_session = session is None
        session = session or Database.get_session()
        try:
            document = session.query(Document).filter(Document.id == doc_id).first()
            if document:
                document.embedding = embedding
                if owns_session:
                    session.commit()
                self._logger_info.info(f'Embedding added for document: {document.document_name}')
            else:
                self._logger_info.info(f'No document found with ID: {doc_id}')
        except SQLAlchemyError as e:
            if owns_session:
                session.rollback()
            self._logger_error.error(f'Error adding embedding for document ID {doc_id}: {e}')
        finally:
            if owns_session:
                session.close()

    def document_exists(self, document_name: str, session: Session | None = None) -> bool:
        """
        Verifica daca exista deja documente cu acest nume in baza de date.
        """
        exists = False
        owns_session = session is None
        session = session or Database.get_session()
        try:
            exists = (
                session.query(Document)
                .filter(Document.document_name == document_name)
                .first()
                is not None
            )
            self._logger_info.info(f"Checked existence for document: {document_name} -> {exists}")
        except SQLAlchemyError as e:
            self._logger_error.error(f"Error checking existence for document {document_name}: {e}")
        finally:
            if owns_session:
                session.close()
        return exists
    
    def delete_all_by_document_name(self, document_name: str, session: Session | None = None):
        """
        Delete all records (chunks/documents) from the database with the given document_name.
        """
        owns_session = session is None
        session = session or Database.get_session()
        try:
            session.query(Document).filter(
                Document.document_name == document_name
            ).delete(synchronize_session=False)
            if owns_session:
                session.commit()
            self._logger_info.info(f"Deleted all chunks for document: {document_name}")
        except SQLAlchemyError as e:
            self._logger_error.error(f"Error deleting document {document_name}: {e}")
            if owns_session:
                session.rollback()
        finally:
            if owns_session:
                session.close()
    
    def get_distinct_document_names(self, session: Session | None = None):
        """
        Returns a list of all distinct document_name values from the documents table.
        """
        owns_session = session is None
        session = session or Database.get_session()
        try:
            names = (
                session.query(Document.document_name)
                .distinct()
                .all()
            )
            return [name[0] for name in names]
        except SQLAlchemyError as e:
            self._logger_error.error(f"Error fetching distinct document names: {e}")
            return []
        finally:
            if owns_session:
                session.close()

    def query_similar_data(self, query_embedding: list[float], top_k: int = 5, session: Session | None = None) -> list[Document]:
        """
        Query for documents most similar to the input query using embeddings.

        Args:
<<<<<<< HEAD
            query_embedding (list[float]): The query embedding to compare.
            top_k (int, optional): The number of top similar documents to return. Defaults to 5.
=======
            query (str): The query string to embed and compare.
            top_k (int, optional): The number of top similar documents to return.
>>>>>>> origin/main

        Returns:
            list[Document]: A list of the most similar documents.
        """
        documents = []
        owns_session = session is None
        session = session or Database.get_session()

        try:
<<<<<<< HEAD
=======
            query_embedding = llm_service.embed_text(query)

>>>>>>> origin/main
            documents = (
                session.query(Document)
                .filter(Document.embedding != None)
                .order_by(Document.embedding.cosine_distance(query_embedding))
                .limit(top_k)
                .all()
            )

            self._logger_info.info(f'{len(documents)} similar documents retrieved for the query.')
        except (openai.RateLimitError, openai.APIConnectionError) as e:
            self._logger_error.error(f'Transient OpenAI error while querying similar data: {e}')
        except openai.BadRequestError as e:
            self._logger_error.error(f'Invalid OpenAI request while querying similar data: {e}')
        except openai.APIError as e:
            self._logger_error.error(f'OpenAI API error while querying similar data: {e}')
        except SQLAlchemyError as e:
            self._logger_error.error(f'Database error while querying similar data: {e}')
        except (AttributeError, IndexError, TypeError) as e:
            self._logger_error.error(f'Unexpected embedding response shape/type while querying similar data: {e}')
        finally:
            if owns_session:
                session.close()

        return documents
