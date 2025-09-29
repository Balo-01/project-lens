from langchain_core.documents import Document
from langchain_community.document_loaders import UnstructuredFileLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from scripts.PDF_ocr.pdf_to_text import (
    read_source_to_bytes,
    _extract_lines_with_pypdf,
    clean_pages_to_text,
)
from scripts.vector_store.document_repository import DocumentsRepository
from scripts.vector_store.models import DocumentModel
from config.config import LoggerConfig
import sys
from typing import List
from pathlib import Path
import re
import json
from config.config import EmbeddingConfig
from utils.logging_setup import get_loggers
import openai

embedding_model = EmbeddingConfig.MODEL
repo = DocumentsRepository()
logger_info, logger_error = get_loggers(LoggerConfig())


def load_documents(input_path) -> List[Document]:

    """
    Loads a PDF or TXT file and returns a list of LangChain Document objects.
    For PDFs, each page is a separate Document;
    for TXT, the whole file is a single Document.

    """
    path = Path(input_path)
    print(path)
    suffix = path.suffix.lower()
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
    except Exception as e:
        logger_error.error(f"Error splitting documents: {e}", exc_info=True)
        raise


def generate_meta_data(chunk, chunk_index=None, total_chunks=None):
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


def add_chunks_into_db(chunks):
    logger_info.info(f"Inserting {len(chunks)} chunks into the database.")

    for i, chunk in enumerate(chunks, 1):
        try:
            meta = generate_meta_data(chunk,
                                      chunk_index=i, total_chunks=len(chunks))
            document_name = Path(meta["source"]).name
            content = chunk.page_content
            metadata = meta

            doc_model = DocumentModel(
                document_name=document_name,
                content=content,
                metadata=metadata
            )
            doc_id = repo.add_document(doc_model)
            repo.add_embedding(doc_id, get_embedding(content))
            logger_info.info(f"Inserted chunk {i} with DB id: {doc_id}")
        except Exception as e:
            logger_error.error(
                f"Error inserting chunk {i}: {e}", exc_info=True
            )


def get_embedding(chunk):
    try:
        logger_info.info("Generating embedding for a chunk.")
        response = openai.embeddings.create(
            input=chunk,
            model=embedding_model
        )
        return response.data[0].embedding
    except Exception as e:
        logger_error.error(f"Error generating embedding: {e}", exc_info=True)
        raise


def file_already_processed(file_path: Path) -> bool:
    """
    Checks if there are already chunks for this file in the database.

    Args:
        file_path (Path): The path to the file to verify.

    Returns:
        bool: True if chunks for this file already exist in the database,
              False otherwise.
    """
    document_name = file_path.name
    return repo.document_exists(document_name)


if __name__ == "__main__":
    try:
        logger_info.info("Embedding pipeline started.")
        documents_folder = Path("documents")
        pdf_files = list(documents_folder.glob("*.pdf"))
        txt_files = list(documents_folder.glob("*.txt"))
        files = pdf_files + txt_files

        if not files:
            print("\nNo PDF or TXT files found in documents/ folder.\n")
            logger_error.error("No input files found in documents/ folder.")
            sys.exit(1)

        for file_path in files:
            if file_already_processed(file_path):
                logger_info.info(
                    f"File {file_path} already processed. Skipping.")
                print(f"File {file_path} already processed. Skipping.")
                continue

            logger_info.info(f"Processing file: {file_path}")
            print(f"Processing file: {file_path}")
            pages = load_documents(file_path)
            chunks = chunk_documents(pages)
            add_chunks_into_db(chunks)

            for i, chunk in enumerate(chunks, 1):
                meta = generate_meta_data(
                        chunk, chunk_index=i, total_chunks=len(chunks))
                logger_info.info(
                    f"Chunk {i} metadata: {json.dumps(meta, ensure_ascii=False)}")

            logger_info.info(
                f"Generated {len(chunks)} chunks.")

            print(f"Embedding pipeline finished successfully. {len(chunks)} chunks processed.")

    except Exception as e:
        logger_error.error(f"Fatal error in main: {e}", exc_info=True)
