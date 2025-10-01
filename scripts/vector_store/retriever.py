import json
from typing import Any

from scripts.vector_store.search import DocumentSearcher, EntityProcessor
from scripts.vector_store.document_repository import DocumentsRepository
from config.config import LoggerConfig, RetrievalConfig
from utils.logging_setup import get_loggers
from utils.prompt_utils import rewrite_prompt, reranking_prompt
import streamlit as st
from pydantic import BaseModel

logger_info, logger_error = get_loggers(LoggerConfig())


class Reranked(BaseModel):
    content: str
    score: float


def rewrite_query(original_query: str, model) -> str:
    """Rewrite query using LLM for better retrieval."""
    if not model:
        return original_query  # fallback

    prompt = rewrite_prompt(original_query)
    response = model.responses.create(
        model=model.model_name,
        input=[{"role": "user", "content": prompt}],
        temperature=RetrievalConfig.REWRITE_TEMPERATURE,
        max_output_tokens=RetrievalConfig.REWRITE_MAX_OUTPUT_TOKENS,
    )
    return response.output_text.strip()


def normalize_scores(exact_results: list[dict]) -> list[dict]:
    """Normalize exact match scores to [0,1]."""
    if not exact_results:
        return []
    max_score = max(r["count"] for r in exact_results) or 1
    for r in exact_results:
        r["norm_score"] = r["count"] / max_score
    return exact_results


def merge_results(
    cosine_results,
    exact_results,
    w_cos=RetrievalConfig.COSINE_WEIGHT,
    w_ex=RetrievalConfig.EXACT_WEIGHT,
):
    """Merge cosine and exact match scores into one final_score."""
    merged = {}
    # cosine results
    for r in cosine_results:
        merged[r["chunk_id"]] = {
            "content": r["content"],
            "document_source": r.get("document_source", "Unknown"),
            "chunk_id": r["chunk_id"],
            "chunk_metadata": r.get("chunk_metadata", {}),
            "cosine_score": r["cosine_score"],
            "ex_score": 0.0,
        }
    # exact results
    for r in exact_results:
        if r["chunk_id"] in merged:
            merged[r["chunk_id"]]["ex_score"] = r["norm_score"]
        else:
            merged[r["chunk_id"]] = {
                "content": r["content"],
                "document_source": r.get("document_source", "Unknown"),
                "chunk_id": r["chunk_id"],
                "chunk_metadata": r.get("chunk_metadata", {}),
                "cosine_score": 0.0,
                "ex_score": r["norm_score"],
            }
    # weighted score
    for m in merged.values():
        m["final_score"] = w_cos * m["cosine_score"] + w_ex * m["ex_score"]
    return list(merged.values())


def rerank_chunks(query: str, chunks: list[dict], model) -> list[tuple[float, dict]]:
    """
    Rerank retrieved chunks by relevance using LLM.
    Return list of (score, chunk_dict) instead of losing metadata.
    """
    if not chunks:
        return []

    chunk_texts = "\n".join(
        f"[{i}] {chunk['content']}" for i, chunk in enumerate(chunks, start=1)
    )

    prompt = reranking_prompt(query, chunk_texts)

    response = model.responses.parse(
        model=model.model_name,
        input=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_output_tokens=RetrievalConfig.RERANK_MAX_OUTPUT_TOKENS,
        text_format=Reranked
    )

    content = response.output_parsed.model_dump()
    scores = json.loads(content['content'])

    scored = []
    for chunk in chunks:
        score_entry = next(
            (p for p in scores['passages'] if p['content'] == chunk['content']),
            None
        )
        score_val = score_entry['score'] if score_entry else 0.0
        scored.append((score_val, chunk))

    return sorted(scored, key=lambda x: x[0], reverse=True)


def rerank_with_ensemble(query, cosine_results, exact_results, model, top_k=5):
    """
    Combine cosine + exact results, rerank with LLM and return final candidates.
    """
    exact_results = normalize_scores(exact_results)
    combined = merge_results(cosine_results, exact_results)
    combined_sorted = sorted(combined, key=lambda x: x["final_score"], reverse=True)
    overfetch = combined_sorted[: top_k * RetrievalConfig.RERANK_OVERFETCH_MULTIPLIER]
    reranked = rerank_chunks(query, overfetch, model)
    return reranked[:top_k]


def retrieve_context(user_input: str, top_k: int = 5) -> list[dict]:
    """
    Retrieve relevant chunks with metadata (content, doc name, page, scores).
    """
    try:
        processor = EntityProcessor()
        ner_result = processor.retrieve_and_mask_entities(user_input)
        masked_input = ner_result["masked_text"]

        searcher = DocumentSearcher(DocumentsRepository())
        cosine_results = searcher.search_cosine(
            masked_input, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
        )

        exact_results = []
        for entity in ner_result["entities"]:
            exact_list = searcher.search_exact(
                entity['text'], top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
            )
            for d in exact_list:
                exact_results.append(d)

        model = st.session_state.models.get("low_temp")

        # ensemble + possible rewrites
        attempts = 0
        current_query = user_input
        final_results = []
        while attempts <= RetrievalConfig.MAX_REWRITES:
            final_results = rerank_with_ensemble(
                current_query, cosine_results, exact_results, model, top_k
            )
            if final_results and final_results[0][0] >= RetrievalConfig.LOW_CONF_THRESHOLD:
                break
            if attempts == RetrievalConfig.MAX_REWRITES:
                break
            rewritten = rewrite_query(current_query, model)
            logger_info.info(f"[retriever] Triggered query rewrite → {rewritten}")
            current_query = rewritten
            cosine_results = searcher.search_cosine(
                current_query, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
            )
            exact_results = searcher.search_exact(
                current_query, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
            )
            attempts += 1

        # build structured results
        results = []
        for score, chunk in final_results:
            results.append({
            "content": chunk.get("content", ""),
            "document_source": chunk.get("document_source", "Unknown"),
            "chunk_id": chunk.get("chunk_id", None),
            "chunk_metadata": chunk.get("chunk_metadata", {}),
            "cosine_score": chunk.get("cosine_score", None), 
            "rerank_score": score                               
        })


        return results

    except Exception as e:
        logger_error.error(f"[retriever] Exception: {e}", exc_info=True)
        return []
