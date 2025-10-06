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


class RerankedList(BaseModel):
    passages: list[Reranked]


def rewrite_query(original_query: str, model) -> str:
    if not model:
        return original_query
    prompt = rewrite_prompt(original_query)
    response = model.responses.create(
        model=model.model_name,
        input=[{"role": "user", "content": prompt}],
        temperature=RetrievalConfig.REWRITE_TEMPERATURE,
        max_output_tokens=RetrievalConfig.REWRITE_MAX_OUTPUT_TOKENS,
    )
    return response.output_text.strip()


def normalize_scores(exact_results: list[dict]) -> list[dict]:
    if not exact_results:
        return []
    max_score = max(r["count"] for r in exact_results) or 1
    for r in exact_results:
        r["norm_score"] = r["count"] / max_score
    return exact_results


def merge_results(cosine_results, exact_results,
                  w_cos=RetrievalConfig.COSINE_WEIGHT,
                  w_ex=RetrievalConfig.EXACT_WEIGHT):
    merged = {}
    for r in cosine_results:
        merged[r["chunk_id"]] = {
            "content": r["content"],
            "document_source": r.get("document_source", "Unknown"),
            "chunk_id": r["chunk_id"],
            "chunk_metadata": r.get("chunk_metadata", {}),
            "cosine_score": r["cosine_score"],
            "ex_score": 0.0,
        }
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
    for m in merged.values():
        m["final_score"] = w_cos * m["cosine_score"] + w_ex * m["ex_score"]
    return list(merged.values())


def rerank_chunks(query: str, chunks: list[dict], model) -> list[tuple[float, dict]]:
    if not chunks:
        return []

    chunk_texts = "\n".join(
        f"[{i}] {chunk['content']}" for i, chunk in enumerate(chunks, start=1)
    )

    prompt = reranking_prompt(query, chunk_texts)
    response = model.responses.create(
        model=model.model_name,
        input=[{"role": "user", "content": prompt}],
        temperature=0.0,
        max_output_tokens=RetrievalConfig.RERANK_MAX_OUTPUT_TOKENS,
    )

    text_output = response.output_text.strip()
    try:
        scores = json.loads(text_output)["passages"]
    except Exception:
        logger_error.error(f"[rerank_chunks] Invalid JSON from LLM: {text_output[:400]}")
        scores = []

    def normalize(text: str) -> str:
        return " ".join(text.lower().split())

    scored = []
    for chunk in chunks:
        entry = next(
            (
                p for p in scores
                if normalize(p["content"][:120]) in normalize(chunk["content"])
                or normalize(chunk["content"][:120]) in normalize(p["content"])
            ),
            None
        )
        score_val = entry["score"] if entry and "score" in entry else 0.0
        scored.append((score_val, chunk))

    logger_info.info(f"[rerank_chunks] Generated scored list: {[(s, len(c['content'])) for s, c in scored]}")
    return sorted(scored, key=lambda x: x[0], reverse=True)


def rerank_with_ensemble(query, cosine_results, exact_results, model, top_k=5):
    exact_results = normalize_scores(exact_results)
    combined = merge_results(cosine_results, exact_results)
    combined_sorted = sorted(combined, key=lambda x: x["final_score"], reverse=True)
    overfetch = combined_sorted[: top_k * RetrievalConfig.RERANK_OVERFETCH_MULTIPLIER]
    return rerank_chunks(query, overfetch, model)[:top_k]


def retrieve_context(user_input: str, top_k: int = 5) -> list[dict]:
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
            exact_results.extend(
                searcher.search_exact(entity['text'], top_k * RetrievalConfig.OVERFETCH_MULTIPLIER)
            )

        model = st.session_state.models.get("low_temp")

        attempts, current_query, final_results = 0, user_input, []
        while attempts <= RetrievalConfig.MAX_REWRITES:
            final_results = rerank_with_ensemble(
                current_query, cosine_results, exact_results, model, top_k
            )
            if final_results and final_results[0][0] >= RetrievalConfig.LOW_CONF_THRESHOLD:
                break
            if attempts == RetrievalConfig.MAX_REWRITES:
                break
            current_query = rewrite_query(current_query, model)
            cosine_results = searcher.search_cosine(
                current_query, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
            )
            exact_results = searcher.search_exact(
                current_query, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
            )
            attempts += 1

        # Build structured results
        results = []
        for score, chunk in final_results:
            if isinstance(chunk, dict):
                results.append({
                    "content": chunk.get("content", ""),
                    "document_source": chunk.get("document_source", "Unknown"),
                    "chunk_id": chunk.get("chunk_id", None),
                    "chunk_metadata": chunk.get("chunk_metadata", {}),
                    "cosine_score": chunk.get("cosine_score", None),
                    "ensemble_score": chunk.get("final_score", None),
                    "rerank_score": score
                })
            else:
                results.append({
                    "content": str(chunk),
                    "document_source": "Unknown",
                    "chunk_id": None,
                    "chunk_metadata": {},
                    "cosine_score": None,
                    "ensemble_score": None,
                    "rerank_score": score
                })


        return results

    except Exception as e:
        logger_error.error(f"[retriever] Exception: {e}", exc_info=True)
        return []
