from __future__ import annotations

from typing import Any, Dict, List

def _pack_chunk(c: Dict[str, Any]) -> Dict[str, Any]:
    """
    Shape a raw retriever chunk into the structure expected by coverage_answer.py.

    Output keys:
      - content: str
      - document_source: str
      - chunk_id: int | str
      - chunk_metadata: {"page": int}
      - cosine_score: float
      - ensemble_score: float
    """
    out: Dict[str, Any] = {}

    # content
    content = c.get("content") or c.get("page_content") or c.get("text") or ""
    out["content"] = str(content)

    md = c.get("metadata") or {}

    # document_source
    doc_src = c.get("document_source") or md.get("document_source") or md.get("source")
    if doc_src is not None:
        out["document_source"] = str(doc_src)

    # chunk_id
    cid = c.get("chunk_id") or md.get("chunk_id") or c.get("id") or md.get("id")
    if cid is not None:
        try:
            out["chunk_id"] = int(cid) if str(cid).isdigit() else str(cid)
        except (TypeError, ValueError):
            out["chunk_id"] = str(cid)

    # chunk_metadata.page
    page = (c.get("chunk_metadata") or {}).get("page")
    if page is None:
        page = md.get("page")
    if page is not None:
        try:
            page = int(page)
        except (TypeError, ValueError):
            pass
        out["chunk_metadata"] = {"page": page}

    # cosine_score
    cos = c.get("cosine_score")
    if cos is None:
        cos = md.get("cosine_score") or c.get("score")
    if cos is not None:
        try:
            out["cosine_score"] = float(cos)
        except (TypeError, ValueError):
            pass

    # ensemble_score (optional)
    ens = c.get("ensemble_score") or md.get("ensemble_score")
    if ens is not None:
        try:
            out["ensemble_score"] = float(ens)
        except (TypeError, ValueError):
            pass

    return out


def _pack_chunks(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Map a list of raw chunks to a JSON-safe list of chunk dictionaries.

    Args:
        chunks: List of raw chunk dictionaries from the retriever.
    """
    return [_pack_chunk(c) for c in chunks]