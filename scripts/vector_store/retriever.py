import json
from typing import Any

from scripts.vector_store.search import DocumentSearcher, EntityProcessor
from scripts.vector_store.document_repository import DocumentsRepository
from config.config import LoggerConfig, RetrievalConfig
from utils.logging_setup import get_loggers
from utils.prompt_utils import rewrite_prompt, reranking_prompt
import streamlit as st
from pydantic import BaseModel

# Initialize loggers
logger_info, logger_error = get_loggers(LoggerConfig())


class Reranked(BaseModel):
    """Model for a single reranked passage returned by the LLM."""
    content: str
    score: float


class RerankedList(BaseModel):
    """List model used for validating JSON output from LLM reranker."""
    passages: list[Reranked]


def rewrite_query(original_query: str, model) -> str:
    """
    Rewrites a user query into a more search-friendly form using the LLM.

    Args:
        original_query (str): The user’s original query.
        model: The model instance used for rewriting.

    Returns:
        str: The rewritten query (or the original if no model is available).
    """
    if not model:
        logger_info.info("[rewrite_query] No model found, returning original query.")
        return original_query

    prompt = rewrite_prompt(original_query)
    logger_info.info(f"[rewrite_query] Prompt sent for rewrite: {prompt}")

    response = model.responses.create(
        model=model.model_name,
        input=[{"role": "user", "content": prompt}],
        temperature=RetrievalConfig.REWRITE_TEMPERATURE,
        max_output_tokens=RetrievalConfig.REWRITE_MAX_OUTPUT_TOKENS,
    )

    rewritten = response.output_text.strip()
    logger_info.info(f"[rewrite_query] Rewritten query: {rewritten}")
    return rewritten


def normalize_scores(exact_results: list[dict]) -> list[dict]:
    """
    Normalizes integer-based exact match scores to [0, 1].

    Args:
        exact_results (list[dict]): Results with raw match counts.

    Returns:
        list[dict]: Normalized results.
    """
    if not exact_results:
        logger_info.info("[normalize_scores] No exact results found.")
        return []

    max_score = max(r["count"] for r in exact_results) or 1
    for r in exact_results:
        r["norm_score"] = r["count"] / max_score
    logger_info.info(f"[normalize_scores] Normalized {len(exact_results)} scores.")
    return exact_results


def merge_results(
    cosine_results,
    exact_results,
    w_cos=RetrievalConfig.COSINE_WEIGHT,
    w_ex=RetrievalConfig.EXACT_WEIGHT
):
    """
    Combines cosine similarity and exact match results into a unified score.

    Args:
        cosine_results (list[dict]): Cosine similarity results.
        exact_results (list[dict]): Exact match results.
        w_cos (float): Weight for cosine scores.
        w_ex (float): Weight for exact scores.

    Returns:
        list[dict]: Merged results with combined 'final_score'.
    """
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

    logger_info.info(f"[merge_results] Merged {len(merged)} chunks.")
    return list(merged.values())


def rerank_chunks(query: str, chunks: list[dict], model) -> list[tuple[float, dict]]:
    """
    Uses an LLM to rerank retrieved chunks by relevance.
    Handles both OpenAI Responses API and LangChain Chat models.
    Cleans Markdown formatting from model outputs before parsing JSON.

    Args:
        query (str): The user query.
        chunks (list[dict]): List of chunks to rerank.
        model: The reranker model instance.

    Returns:
        list[tuple[float, dict]]: List of (score, chunk) tuples sorted by score.
    """
    if not chunks:
        logger_info.info("[rerank_chunks] No chunks to rerank.")
        return []
    if not model:
        logger_error.error("[rerank_chunks] Model is None — skipping rerank.")
        return [(0.0, c) for c in chunks]

    # Build rerank prompt
    chunk_texts = "\n".join(f"[{i}] {chunk['content']}" for i, chunk in enumerate(chunks, start=1))
    prompt = reranking_prompt(query, chunk_texts)
    logger_info.info(f"[rerank_chunks] Prompt sent to LLM: {prompt[:250]}...")

    scores = []
    text_output = ""

    try:
        # Handle model type
        if hasattr(model, "responses"):  # OpenAI Responses API
            response = model.responses.create(
                model=model.model_name,
                input=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_output_tokens=RetrievalConfig.RERANK_MAX_OUTPUT_TOKENS,
            )
            text_output = getattr(response, "output_text", "").strip()
        else:  # LangChain model
            response = model.invoke(prompt)
            text_output = getattr(response, "content", str(response)).strip()

        # Clean Markdown formatting
        text_output = (
            text_output.replace("```json", "")
            .replace("```", "")
            .replace("json", "", 1)
            .strip()
        )

        logger_info.info(f"[rerank_chunks] Raw LLM output: {text_output[:400]}")

        try:
            parsed = json.loads(text_output)
        except json.JSONDecodeError:
            logger_error.error(f"[rerank_chunks] Invalid JSON from LLM: {text_output[:400]}")
            parsed = {}

        # Extract scores
        if isinstance(parsed, dict) and "passages" in parsed:
            scores = parsed["passages"]
        elif isinstance(parsed, list):
            scores = parsed
        else:
            logger_error.error(f"[rerank_chunks] Unexpected JSON structure: {parsed}")
            scores = []

    except Exception as e:
        logger_error.error(f"[rerank_chunks] Exception during rerank: {e}", exc_info=True)
        scores = []

    # Match chunks with their scores
    def normalize(text: str) -> str:
        return " ".join(text.lower().split())

    scored = []
    for chunk in chunks:
        entry = next(
            (
                p for p in scores
                if normalize(p.get("content", "")[:120]) in normalize(chunk["content"])
                or normalize(chunk["content"][:120]) in normalize(p.get("content", ""))
            ),
            None
        )
        score_val = entry.get("score", 0.0) if entry else 0.0
        scored.append((score_val, chunk))

    logger_info.info(f"[rerank_chunks] Generated scored list: {[(s, len(c['content'])) for s, c in scored]}")
    return sorted(scored, key=lambda x: x[0], reverse=True)


def rerank_with_ensemble(query, cosine_results, exact_results, model, top_k=5):
    """
    Applies ensemble scoring and LLM reranking to produce final ranked chunks.

    Args:
        query (str): The user query.
        cosine_results (list[dict]): Results from cosine similarity search.
        exact_results (list[dict]): Results from exact match search.
        model: Reranker model.
        top_k (int): Number of results to return.

    Returns:
        list[tuple[float, dict]]: Reranked results.
    """
    logger_info.info(f"[rerank_with_ensemble] Starting rerank for query: {query}")
    exact_results = normalize_scores(exact_results)
    combined = merge_results(cosine_results, exact_results)
    combined_sorted = sorted(combined, key=lambda x: x["final_score"], reverse=True)
    overfetch = combined_sorted[: top_k * RetrievalConfig.RERANK_OVERFETCH_MULTIPLIER]
    reranked = rerank_chunks(query, overfetch, model)
    logger_info.info(f"[rerank_with_ensemble] Finished rerank for {len(reranked)} chunks.")
    return reranked[:top_k]


def retrieve_context(user_input: str, top_k: int = 5) -> list[dict]:
    """
    Retrieves relevant document chunks using semantic similarity, exact match,
    and LLM reranking for optimal ordering.

    Args:
        user_input (str): The user's input question.
        top_k (int): Number of top results to retrieve.

    Returns:
        list[dict]: Reranked chunks with metadata and scores.
    """
    try:
        processor = EntityProcessor()
        ner_result = processor.retrieve_and_mask_entities(user_input)
        masked_input = ner_result["masked_text"]

        searcher = DocumentSearcher(DocumentsRepository())
        cosine_results = searcher.search_cosine(
            masked_input, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
        )

        logger_info.info(f"[retrieve_context] NER Result: {ner_result}")
        logger_info.info(f"[retrieve_context] Cosine hits: {len(cosine_results)}")

        exact_results = []
        for entity in ner_result["entities"]:
            exact_list = searcher.search_exact(entity["text"], top_k * RetrievalConfig.OVERFETCH_MULTIPLIER)
            exact_results.extend(exact_list)
        logger_info.info(f"[retrieve_context] Exact hits: {len(exact_results)}")

        model = st.session_state.models.get("low_temp")

        attempts, current_query, final_results = 0, user_input, []
        while attempts <= RetrievalConfig.MAX_REWRITES:
            logger_info.info(f"[retrieve_context] Rerank attempt {attempts + 1}")
            final_results = rerank_with_ensemble(current_query, cosine_results, exact_results, model, top_k)
            if final_results and final_results[0][0] >= RetrievalConfig.LOW_CONF_THRESHOLD:
                break
            if attempts == RetrievalConfig.MAX_REWRITES:
                break
            rewritten = rewrite_query(current_query, model)
            logger_info.info(f"[retrieve_context] Query rewritten → {rewritten}")
            current_query = rewritten
            cosine_results = searcher.search_cosine(current_query, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER)
            exact_results = searcher.search_exact(current_query, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER)
            attempts += 1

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

        logger_info.info(f"[retrieve_context] Returning {len(results)} final results.")
        return results

    except Exception as e:
        logger_error.error(f"[retriever] Exception: {e}", exc_info=True)
        return []
