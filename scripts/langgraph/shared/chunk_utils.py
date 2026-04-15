from __future__ import annotations

from typing import Any, Dict, List


def _pack_chunk(chunk: Dict[str, Any]) -> Dict[str, Any]:
    """Shape a raw retriever chunk into a JSON-safe context dictionary."""
    out: Dict[str, Any] = {}

    content = chunk.get("content") or chunk.get("page_content") or chunk.get("text") or ""
    out["content"] = str(content)

    metadata = chunk.get("metadata") or {}

    document_source = chunk.get("document_source") or metadata.get("document_source") or metadata.get("source")
    if document_source is not None:
        out["document_source"] = str(document_source)

    chunk_id = chunk.get("chunk_id") or metadata.get("chunk_id") or chunk.get("id") or metadata.get("id")
    if chunk_id is not None:
        try:
            out["chunk_id"] = int(chunk_id) if str(chunk_id).isdigit() else str(chunk_id)
        except Exception:
            out["chunk_id"] = str(chunk_id)

    page = (chunk.get("chunk_metadata") or {}).get("page")
    if page is None:
        page = metadata.get("page")
    if page is not None:
        try:
            page = int(page)
        except Exception:
            pass
        out["chunk_metadata"] = {"page": page}

    cosine_score = chunk.get("cosine_score")
    if cosine_score is None:
        cosine_score = metadata.get("cosine_score") or chunk.get("score")
    if cosine_score is not None:
        try:
            out["cosine_score"] = float(cosine_score)
        except Exception:
            pass

    ensemble_score = chunk.get("ensemble_score") or metadata.get("ensemble_score")
    if ensemble_score is not None:
        try:
            out["ensemble_score"] = float(ensemble_score)
        except Exception:
            pass

    return out


def _pack_chunks(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Map raw retriever chunks to JSON-safe chunk dictionaries."""
    return [_pack_chunk(chunk) for chunk in chunks]