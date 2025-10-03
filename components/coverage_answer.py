import streamlit as st

if "tooltip_css" not in st.session_state:
    st.markdown("""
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
    """, unsafe_allow_html=True)
    st.session_state.tooltip_css = True


def coverage_answer_builder(query: str, retrieved_chunks: list, persona: str) -> str:
    if not retrieved_chunks:
        return (
            "❓ I couldn’t find a clear answer in the available documents. "
            "Would you like me to escalate this to a human agent?\n\n"
            "_Disclaimer: General info only, not a binding coverage decision._"
        )

    coverage_yes, coverage_no = [], []
    for chunk in retrieved_chunks:
        text = chunk.get("content", "").lower()
        if "cover" in text or "included" in text:
            coverage_yes.append(chunk)
        elif "exclude" in text or "not covered" in text:
            coverage_no.append(chunk)

    if coverage_yes and not coverage_no:
        verdict = "✅ Yes, this coverage is included."
        conditions = coverage_yes
    elif coverage_no and not coverage_yes:
        verdict = "❌ No, this coverage is excluded."
        conditions = coverage_no
    else:
        verdict = "⚖️ It depends – some conditions or exclusions may apply."
        conditions = retrieved_chunks

    intro = {
        "POLICYHOLDER": "Here’s what I found, step by step:\n\n",
        "PROSPECT": "",
        "BROKER": "Professional summary of coverage terms:\n\n",
    }.get(persona, "")

    verdict_text = (
        f"{intro}**Answer:** {verdict}\n\n"
        "_Disclaimer: General info only, not a binding coverage decision._"
    )

    st.markdown("### Supporting references")
    for c in conditions:
        source = c.get("document_source", "Unknown document")
        cid = c.get("chunk_id", "?")
        page = c.get("chunk_metadata", {}).get("page", "?")
        cosine = c.get("cosine_score", None)
        ensemble = c.get("ensemble_score", None)
        snippet = c.get("content", "")

        tooltip = f"Doc: {source} | Chunk {cid} | Page {page}"
        if cosine is not None:
            tooltip += f" | Cosine {cosine:.2f}"
        if ensemble is not None:
            tooltip += f" | Ensemble {ensemble:.2f}"

        st.markdown(
            f"""
            <div class="tooltip">📄 {source} (Chunk {cid})
              <span class="tooltiptext">{tooltip}</span>
            </div>
            """,
            unsafe_allow_html=True
        )

        with st.expander(f"See details from {source} (Chunk {cid}, Page {page})"):
            if cosine is not None:
                st.markdown(f"**Cosine Score:** {cosine:.2f}")
            if ensemble is not None:
                st.markdown(f"**Ensemble Score:** {ensemble:.2f}")
            st.markdown("---")
            st.markdown(snippet)

    return verdict_text
