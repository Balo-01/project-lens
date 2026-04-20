from openai import OpenAI
import sys
from pathlib import Path

from services.llm_service import get_llm_service, setup_llm_service
from warnings import deprecated

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT)) 

from sqlalchemy import text
from config.settings import AppSettings, load_settings
from scripts.vector_store.database import Database
from scripts.vector_store.document_repository import DocumentsRepository
from scripts.vector_store.document import Document
from scripts.vector_store.models import DocumentModel
from utils.openai_monitor import setup_openai_monitor

# This file is just an example and should be deleted after the actual logic is implemented

@deprecated("This file is just an example and should be deleted after the actual logic is implemented ")
def main(settings: AppSettings) -> None:
    setup_openai_monitor()
    setup_llm_service(settings)
    Database.configure(settings.database)

    # Database schema inspection
    with Database.get_session() as session:
        result = session.execute(
            text("""
                SELECT table_name, column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_schema = 'public'
                ORDER BY table_name, ordinal_position;
            """)
        )

        current_table = None
        for row in result.fetchall():
            table, col, dtype, nullable, default = row
            if table != current_table:
                print(f"\nTable: {table}")
                current_table = table
            print(f"  {col:20} {dtype:20} {'NULL' if nullable == 'YES' else 'NOT NULL'} Default: {default}")

    repo = DocumentsRepository()

    # Inserting documents into the database
    document_name: str = "Liverpool FC History"
    text_documents: list[str] = [
        "Liverpool Football Club was founded in 1892 after a dispute between Everton FC and John Houlding, the owner of Anfield. Houlding decided to form a new team to occupy the ground, and Liverpool quickly rose through the English football system. By 1901, they had already secured their first league title, marking the beginning of their long and decorated history.",
        "Anfield has been Liverpool’s home since the club’s creation, and it is regarded as one of the most iconic stadiums in football. The famous Kop stand has long been known for its passionate support, creating an atmosphere that often intimidates visiting teams. Before every home match, fans sing “You’ll Never Walk Alone,” a tradition that has become synonymous with the club’s identity.",
        "Liverpool has a rich history in European competitions, with their first European Cup win coming in 1977. Over the decades, they have built a reputation as one of the continent’s most successful clubs, claiming six Champions League titles. The 2019 victory in Madrid, where they defeated Tottenham Hotspur 2–0, reaffirmed their place among Europe’s elite after years of rebuilding.",
        "When Jürgen Klopp was appointed manager in 2015, Liverpool was in need of a revival. Through his charismatic leadership and high-intensity playing style, Klopp transformed the team into one of the best in the world. Under his guidance, Liverpool ended a 30-year wait for a league title by winning the Premier League in the 2019–20 season with 99 points.",
        "In recent years, players such as Mohamed Salah, Sadio Mané, and Virgil van Dijk have become central figures in Liverpool’s success. Salah, in particular, has broken numerous scoring records since joining from AS Roma in 2017. Together, this group helped Liverpool lift the Champions League in 2019 and the Premier League the following year, cementing their status as club legends."
    ]

    for idx, doc in enumerate(text_documents, start=1):
        metadata = {
            "chunk_id": idx,
            "page": 1,
            "length": len(doc.split()),
            "section": "Section 1"
        }

        document: DocumentModel = DocumentModel(
            document_name=document_name,
            content=doc,
            metadata=metadata
        )

        repo.add_document(document)

    # Get a document by ID
    document: Document = repo.get_document(doc_id=7) # Change the ID based on your inserted documents
    if document:
        print(f"\nRetrieved Document ID {document.id}:")
        print(f"Name: {document.document_name}")
        print(f"Content: {document.content}")
        print(f"Metadata: {document.meta}")
        print(f"Embedding: {document.embedding}")
        print(f"Created At: {document.created_at}")
    else:
        print("Document not found.")

    # Get all documents
    documents: list[Document] = repo.list_documents()
    print(f"\nTotal Documents: {len(documents)}")
    for doc in documents:
        print(f"\nRetrieved Document ID {doc.id}:")
        print(f"Name: {doc.document_name}")
        print(f"Content: {doc.content}")
        print(f"Metadata: {doc.meta}")
        print(f"Embedding: {doc.embedding}")
        print(f"Created At: {doc.created_at}")

    # Add embeddings to documents
    client: OpenAI = OpenAI(api_key=settings.openai.api_key)

    for doc in documents:
        response = client.embeddings.create(
            input=doc.content,
            model="text-embedding-3-large"
        )

        embedding = response.data[0].embedding

        repo.add_embedding(doc.id, embedding)

    # Query similar documents
    query: str = "Who founded Liverpool FC?"
    results: list[Document] = repo.query_similar_data(
        get_llm_service().embed_text(query),
        top_k=3,
    )
    print(f"\nTop {len(results)} results for query: '{query}'")
    for entry in results:
        print(f"\nDocument ID {entry.id}:")
        print(f"Name: {entry.document_name}")
        print(f"Content: {entry.content}")
        print(f"Metadata: {entry.meta}")
        print(f"Embedding: {entry.embedding}")
        print(f"Created At: {entry.created_at}")

    # New test - return id after adding a document
    new_document: DocumentModel = DocumentModel(
        document_name="Test Document",
        content="This is a test document for verifying the add_document method.",
        metadata={"test_key": "test_value"}
    )

    new_doc_id: int | None = repo.add_document(new_document)
    if new_doc_id:
        print(f"\nNew document added with ID: {new_doc_id}")
    else:
        print("Failed to add new document.")


if __name__ == '__main__':
    main(settings=load_settings())
