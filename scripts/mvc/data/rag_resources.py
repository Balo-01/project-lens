import streamlit as st

from scripts.vector_store.retriever import RetrievalDeps
from scripts.vector_store.document_repository import DocumentsRepository
from scripts.vector_store.search import DocumentSearcher, EntityProcessor


def initialize_rag_resources() -> None:
    if not st.session_state.get("chat_available", True):
        return

    if st.session_state.get("rag_repo") is None:
        st.session_state.rag_repo = DocumentsRepository()

    if st.session_state.get("searcher") is None:
        st.session_state.searcher = DocumentSearcher(st.session_state.rag_repo)

    if st.session_state.get("ner_model") is None:
        st.session_state.ner_model = EntityProcessor()

    if st.session_state.get("retrieval_deps") is None:
        st.session_state.retrieval_deps = RetrievalDeps(
            ner_model=st.session_state.ner_model,
            rerank_model=st.session_state.models.get("low_temp"),
            searcher=st.session_state.searcher,
        )

    st.session_state.rag_ready = True
