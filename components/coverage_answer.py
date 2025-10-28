import streamlit as st

if "tooltip_css" not in st.session_state:
    st.markdown(
        """
    <style>
    .tooltip {
      position: relative;
      display: inline-block;
      cursor: help;
      font-weight: 500;
      color: #2c3e50;
    }
    .tooltip .tooltiptext {
      visibility: hidden;
      width: max-content;
      max-width: 400px;
      background-color: #444;
      color: #fff;
      text-align: left;
      border-radius: 6px;
      padding: 5px;
      position: absolute;
      z-index: 1;
      bottom: 125%;
      left: 50%;
      transform: translateX(-50%);
      opacity: 0;
      transition: opacity 0.3s;
      font-size: 0.85em;
    }
    .tooltip:hover .tooltiptext {
      visibility: visible;
      opacity: 1;
    }
    </style>
    """,
        unsafe_allow_html=True,
    )
    st.session_state.tooltip_css = True


def coverage_answer_builder(query: str, retrieved_chunks: list, persona: str) -> None:
    """
    Display supporting references for RAG answers.
    Shows tooltips with metadata and expanders with full chunk content.
    """

    relevant_chunks = [
        c for c in retrieved_chunks if (c.get("cosine_score") or 0) >= 0.30
    ]

    if not relevant_chunks:
        return

    st.markdown("### Supporting references")
    for c in relevant_chunks:
        source = c.get("document_source", "Unknown document")
        cid = c.get("chunk_id", "?")
        page = c.get("chunk_metadata", {}).get("page", "?")
        cosine = c.get("cosine_score", None)
        ensemble = c.get("ensemble_score", None)
        snippet = c.get("content", "")
        final_score = c.get("final_score", c.get("rerank_score", None))

        tooltip = f"Doc: {source} | Chunk {cid} | Page {page}"
        if cosine is not None:
            tooltip += f" | Cosine {cosine:.2f}"
        if ensemble is not None:
            tooltip += f" | Ensemble {ensemble:.2f}"
        if final_score is not None:
            tooltip += f" | Reranker {final_score:.2f}"

        st.markdown(
            f"""
            <div class="tooltip">📄
              <span class="tooltiptext">{" "}{tooltip}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander(f"See details from {source} (Chunk {cid}, Page {page})"):
            if cosine is not None:
                st.markdown(f"**Cosine Score:** {cosine:.2f}")
            if ensemble is not None:
                st.markdown(f"**Ensemble Score:** {ensemble:.2f}")
            if final_score is not None:
                st.markdown(f"**Reranker Score:** {final_score:.2f}")
            st.markdown("---")
            st.markdown(snippet)
