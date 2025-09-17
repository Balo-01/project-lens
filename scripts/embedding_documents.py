from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, UnstructuredFileLoader

from langchain_text_splitters import RecursiveCharacterTextSplitter
from scripts.PDF_ocr.pdf_to_text import read_source_to_bytes, _extract_lines_with_pypdf, clean_pages_to_text
from scripts.vector_store.document_repository import DocumentsRepository
from scripts.vector_store.models import DocumentModel


from typing import List
from pathlib import Path
import tiktoken
import re
import json
repo = DocumentsRepository()


def load_documents(input_path)->List[Document]:

    """
    Loads a PDF or TXT file and returns a list of LangChain Document objects.
    For PDFs, each page is a separate Document; for TXT, the whole file is a single Document.
    """
    path=Path(input_path)
    suffix = path.suffix.lower()

    if suffix==".pdf":
        pdf_bytes = read_source_to_bytes(str(path), size_cap_mb=80)
        pages = _extract_lines_with_pypdf(pdf_bytes, max_pages=None)
        docs = []
        for i, page in enumerate(pages):
            cleaned = clean_pages_to_text([page], band_lines=3)
            print(cleaned)
            cleaned = remove_delimiters(cleaned.strip())  
            docs.append(Document(
                page_content=cleaned,
                metadata={"source": str(path), "page": i + 1},

            ))
        return docs
    elif suffix==".txt":
        return UnstructuredFileLoader(str(path)).load()
    else:
        raise ValueError("Only PDF and TXT files are supported!")

def remove_delimiters(text: str) -> str:
    """
    Elimină linii de tip delimitator (ex: linii cu doar - sau = sau alte caractere repetitive).
    """
    return re.sub(r'^[\s\-=_]{3,}$', '', text, flags=re.MULTILINE)

def chunk_documents(docs: List[Document], chunk_size: int = 500, overlap: int=75)-> List[Document]:
    """  
    Splits documents into smaller chunks with overlap, preserving metadata.
    """
    splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        
    )
    return splitter.split_documents(docs)


def generate_meta_data(chunk, chunk_index=None, total_chunks=None):
    """
    Generează metadata pentru un chunk.
    """
    metadata = {
        "source": chunk.metadata.get("source"),
        "page": chunk.metadata.get("page"),
        "content": chunk.page_content
    }
    if chunk_index is not None:
        metadata["chunk_index"] = chunk_index
    if total_chunks is not None:
        metadata["total_chunks"] = total_chunks
    return metadata

def add_chunks_into_db(chunks):
     for i, chunk in enumerate(chunks, 1):
        meta = generate_meta_data(chunk, chunk_index=i, total_chunks=len(chunks))
        document_name = Path(meta["source"]).name  
        content = meta["content"]
        metadata = meta  

        doc_model = DocumentModel(
            document_name=document_name,
            content=content,
            metadata=metadata
        )
        doc_id = repo.add_document(doc_model)
        print(f"Inserted chunk {i} with DB id: {doc_id}")

if __name__ == "__main__":
    input_path = input("enter a file")
    pages = load_documents(input_path)
    chunks = chunk_documents(pages)
    enc = tiktoken.encoding_for_model("text-embedding-ada-002")

    add_chunks_into_db(chunks)
    # for i, chunk in enumerate(chunks, 1):
    #     meta = generate_meta_data(chunk, chunk_index=i, total_chunks=len(chunks))
    #     print(json.dumps(meta, indent=2, ensure_ascii=False)) 
    #     print("-" * 40)
      
    print(f"Generated {len(chunks)} chunks")
 
  
