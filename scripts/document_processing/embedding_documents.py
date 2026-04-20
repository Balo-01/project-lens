from langchain_core.documents import Document
from langchain_community.document_loaders import UnstructuredFileLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from utils.pdf_to_text import (
    read_source_to_bytes,
    _extract_lines_with_pypdf,
    clean_pages_to_text,
)

from scripts.vector_store.document_repository import DocumentsRepository
from scripts.vector_store.models import DocumentModel
from config.config import LoggerConfig
from typing import List
from pathlib import Path
import re
import json
from pydantic import ValidationError
from utils.logging_setup import get_loggers
from services.llm_service import get_llm_service
import openai


def _get_module_loggers():
    return get_loggers(LoggerConfig())


def _get_repo() -> DocumentsRepository:
    return DocumentsRepository()


def load_documents(input_path) -> List[Document]:

    """
    Loads a PDF or TXT file and returns a list of LangChain Document objects.
    For PDFs, each page is a separate Document;
    for TXT, the whole file is a single Document.

    """
    path = Path(input_path)
    suffix = path.suffix.lower()
    logger_info, logger_error = _get_module_loggers()
    logger_info.info(f"Loading documents from {input_path}")

    if suffix == ".pdf":
        pdf_bytes = read_source_to_bytes(str(path), size_cap_mb=80)
        pages = _extract_lines_with_pypdf(pdf_bytes, max_pages=None)
        docs = []
        for i, page in enumerate(pages):
            cleaned = clean_pages_to_text([page], band_lines=3)
            cleaned = remove_delimiters(cleaned.strip())
            docs.append(Document(
                page_content=cleaned,
                metadata={"source": str(path), "page": i + 1},

            ))
        logger_info.info(f"Loaded {len(docs)} pages from PDF.")
        return docs
    elif suffix == ".txt":
        logger_info.info("Detected TXT file. Loading content...")
        docs = UnstructuredFileLoader(str(path)).load()
        logger_info.info(f"Loaded {len(docs)} documents from TXT.")
        return docs
    else:
        logger_error.error("Unsupported file type!")
        raise ValueError("Only PDF and TXT files are supported!")


def remove_delimiters(text: str) -> str:
    """
    Removes delimiter lines
    (e.g., lines containing only - or = or other repetitive characters).
    """
    return re.sub(r'^\s*[\W_]{3,}\s*$', '', text, flags=re.MULTILINE)


def chunk_documents(docs: List[Document],
                    chunk_size: int = 400,
                    overlap: int = 80) -> List[Document]:
    """
    Splits documents into smaller chunks with overlap, preserving metadata.
    """
    logger_info, logger_error = _get_module_loggers()
    logger_info.info(
        f"Splitting {len(docs)} documents into chunks "
        f"(chunk_size={chunk_size}, overlap={overlap})"
    )
    try:
        splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            separators=[
                r"^[Ss]ection\s+\d+\s*:[^\n]*",
                r"^\d+\.\s+[^\n]+",
                "\n\n", "\n", " "
            ],
            is_separator_regex=True
        )
        chunks = splitter.split_documents(docs)
        logger_info.info(f"Generated {len(chunks)} chunks.")
        return chunks
    except ValueError as e:
        logger_error.error(f"Invalid splitter configuration: {e}", exc_info=True)
        raise
    except (AttributeError, TypeError) as e:
        logger_error.error(f"Document structure/type error while splitting: {e}", exc_info=True)
        raise


def generate_meta_data(chunk, chunk_index=None, total_chunks=None) -> dict:
    """
    Generates metadata for a chunk.
    """
    metadata = {
        "source": chunk.metadata.get("source"),
        "page": chunk.metadata.get("page"),
    }
    if chunk_index is not None:
        metadata["chunk_index"] = chunk_index
    if total_chunks is not None:
        metadata["total_chunks"] = total_chunks
    return metadata


def add_chunks_into_db(chunks) -> None:
    logger_info, logger_error = _get_module_loggers()
    logger_info.info(f"Inserting {len(chunks)} chunks into the database.")

    for i, chunk in enumerate(chunks, 1):
        try:
            meta = generate_meta_data(chunk,
                                      chunk_index=i, total_chunks=len(chunks))
            source = meta.get("source")
            if not source:
                raise ValueError("Chunk metadata must include a source path.")

            document_name = Path(source).name
            content = chunk.page_content
            metadata = meta

            doc_model = DocumentModel(
                document_name=document_name,
                content=content,
                metadata=metadata
            )
            repo = _get_repo()
            doc_id = repo.add_document(doc_model)
            if doc_id is None:
                raise RuntimeError(
                    f"Failed to persist chunk {i} for document {document_name}."
                )

            repo.add_embedding(doc_id, get_embedding(content))
            logger_info.info(f"Inserted chunk {i} with DB id: {doc_id}")

        except (openai.RateLimitError, openai.APIConnectionError) as e:
            logger_error.error(
                f"Transient OpenAI error inserting chunk {i}: {e}", exc_info=True
            )
        except openai.BadRequestError as e:
            logger_error.error(
                f"Bad OpenAI request for chunk {i}: {e}", exc_info=True
            )
        except openai.APIError as e:
            logger_error.error(
                f"OpenAI API error inserting chunk {i}: {e}", exc_info=True
            )
        except (ValidationError, ValueError) as e:
            logger_error.error(
                f"Validation/data error inserting chunk {i}: {e}", exc_info=True
            )
        except (AttributeError, TypeError) as e:
            logger_error.error(
                f"Chunk object/type error inserting chunk {i}: {e}", exc_info=True
            )
        except (RuntimeError, OSError) as e:
            logger_error.error(
                f"Storage/runtime error inserting chunk {i}: {e}", exc_info=True
            )


def get_embedding(text: str) -> List[float]:
    logger_info, logger_error = _get_module_loggers()
    try:
        logger_info.info("Generating embedding via llm_service.")
        return get_llm_service().embed_text(text)

    except (openai.RateLimitError, openai.APIConnectionError) as e:
        logger_error.error(f"Transient OpenAI error generating embedding: {e}", exc_info=True)
        raise
    except openai.BadRequestError as e:
        logger_error.error(f"Bad OpenAI request generating embedding: {e}", exc_info=True)
        raise
    except openai.APIError as e:
        logger_error.error(f"OpenAI API error generating embedding: {e}", exc_info=True)
        raise
    except (AttributeError, TypeError, IndexError) as e:
        logger_error.error(f"Unexpected embedding response/type error: {e}", exc_info=True)
        raise


def process_and_store_file(file_path) -> None:
    """
    Loads, chunks, embeds and stores a document, with detailed logging.
    """
    logger_info, logger_error = _get_module_loggers()
    logger_info.info(f"Processing file: {file_path}")
    try:
        pages = load_documents(file_path)
        chunks = chunk_documents(pages)
        add_chunks_into_db(chunks)

        for i, chunk in enumerate(chunks, 1):
            meta = generate_meta_data(
                chunk, chunk_index=i, total_chunks=len(chunks)
            )
            logger_info.info(
                f"Chunk {i} metadata: {json.dumps(meta, ensure_ascii=False)}"
            )

        logger_info.info(
            f"Generated {len(chunks)} chunks for {file_path}."
        )

    except (openai.RateLimitError, openai.APIConnectionError) as e:
        logger_error.error(f"Transient OpenAI error processing {file_path}: {e}", exc_info=True)
    except openai.BadRequestError as e:
        logger_error.error(f"Bad OpenAI request processing {file_path}: {e}", exc_info=True)
    except openai.APIError as e:
        logger_error.error(f"OpenAI API error processing {file_path}: {e}", exc_info=True)
    except (ValidationError, ValueError) as e:
        logger_error.error(f"Validation/data error processing {file_path}: {e}", exc_info=True)
    except (AttributeError, TypeError) as e:
        logger_error.error(f"Type/attribute error processing {file_path}: {e}", exc_info=True)
    except (RuntimeError, OSError) as e:
        logger_error.error(f"Runtime/storage error processing {file_path}: {e}", exc_info=True)
