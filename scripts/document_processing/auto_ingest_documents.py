import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[2]  # scripts/document_processing/... -> repo root
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))  # make config, scripts, and utils importable from any cwd
    
from scripts.vector_store.document_repository import DocumentsRepository
from scripts.vector_store.database import Database
from config.settings import AppSettings, load_settings
from config.config import LoggerConfig
from services.llm_service import setup_llm_service

from config.paths import DOCUMENTS_DIR
from scripts.document_processing.embedding_documents import (
    process_and_store_file,
)
from utils.logging_setup import get_loggers
from utils.openai_monitor import setup_openai_monitor


def _get_module_loggers():
    return get_loggers(LoggerConfig())


def get_all_files_from_folder(documents_folder: Path) -> list[Path]:
    """
    Returns a list of all PDF and TXT files (as Path objects)
    from the given folder.
    """

    pdf_files = list(documents_folder.glob("*.pdf"))
    txt_files = list(documents_folder.glob("*.txt"))
    files = pdf_files + txt_files
    return files


def get_all_files_from_db(repo: DocumentsRepository) -> set[str]:
    """
    Returns a set of all distinct document names
    currently stored in the database.
    """
    distinct_names = repo.get_distinct_document_names()
    return set(distinct_names)


def remove_deleted_files_from_db(
            repo: DocumentsRepository, files_from_db: set[str], files_from_folder: list[Path]) -> None:
    """
    Removes from the database all documents
    that no longer exist in the folder.
    """
    files_from_folder = set(f.name for f in files_from_folder)
    files_for_delete = files_from_db - files_from_folder
    logger_info, logger_error = _get_module_loggers()

    for file in files_for_delete:
        logger_info.info(f"Deleting from DB chunks from : {file}")
        repo.delete_all_by_document_name(file)


def ingest_new_files_from_folder(
            files_from_db: set[str], files_from_folder: list[Path], folder_path: Path) -> None:
    """
    Processes and inserts into the database all files
    from the folder that are not already in the database.
    """
    files_from_folder = set(f.name for f in files_from_folder)
    files_for_add = files_from_folder - files_from_db

    for file_name in files_for_add:
        file_path = folder_path / file_name
        process_and_store_file(file_path)


def main(settings: AppSettings, folder_path: Path = DOCUMENTS_DIR) -> None:
    setup_openai_monitor()
    setup_llm_service(settings)
    Database.configure(settings.database)
    repo = DocumentsRepository()
    logger_info, logger_error = _get_module_loggers()

    files_from_db = get_all_files_from_db(repo)
    logger_info.info(f"Files in DB: {files_from_db}")

    files_from_folder = get_all_files_from_folder(folder_path)
    logger_info.info(f"Files in folder: {[f.name for f in files_from_folder]}")

    remove_deleted_files_from_db(repo, files_from_db, files_from_folder)
    ingest_new_files_from_folder(files_from_db, files_from_folder, folder_path)


if __name__ == "__main__":
    main(settings=load_settings())
