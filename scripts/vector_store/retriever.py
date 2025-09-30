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
    """
    Uses an LLM to rewrite a query into a more search-friendly form.

    The function sends the original query to the model with a rewrite prompt,
    requesting a clearer, keyword-rich version of the query for improved retrieval.

    Args:
        original_query (str): The user’s original query.
        model: The LLM model instance used for rewriting.

    Returns:
        str: The rewritten query string (or the original if no model is available).
    """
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
    """
    Normalizes integer-based exact-match scores to the range [0,1].

    The maximum score across all results is used as the denominator.
    If the results list is empty, it is returned unchanged.

    Args:
        exact_results (list[dict]): List of results with raw integer "score" values.

    Returns:
        list[dict]: Same results with an added "norm_score" key scaled to [0,1].
    """
    if not exact_results:  # handle empty case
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
    """
    Merges cosine-similarity and exact-match results into a unified score.

    Each chunk is given two scores (cosine and normalized exact), and a weighted
    sum is computed to produce the final ensemble score. Missing values are treated as 0.

    Args:
        cosine_results (list[dict]): Cosine similarity results with "score" values.
        exact_results (list[dict]): Exact-match results with "norm_score" values.
        w_cos (float, optional): Weight for cosine similarity. Defaults to RetrievalConfig.COSINE_WEIGHT.
        w_ex (float, optional): Weight for exact-match score. Defaults to RetrievalConfig.EXACT_WEIGHT.

    Returns:
        list[dict]: Merged results with combined "final_score".
    """
    merged = {}
    # cosine
    for r in cosine_results:
        merged[r["chunk_id"]] = {
            "content": r["content"],
            "cos_score": r["cosine_score"],
            "ex_score": 0.0,
        }
    logger_info.info(f"[DEBUG] Merged after cosine: {merged}")
    # exact
    for r in exact_results:
        if r["id"] in merged:
            merged[r["chunk_id"]]["ex_score"] = r["norm_score"]
        else:
            merged[r["chunk_id"]] = {
                "content": r["content"],
                "cos_score": 0.0,
                "ex_score": r["norm_score"],
            }
    logger_info.info(f"[DEBUG] Merged after exact: {merged}")
    # weighted score
    for m in merged.values():
        m["final_score"] = w_cos * m["cos_score"] + w_ex * m["ex_score"]
    logger_info.info(f"[DEBUG] Merged after final score: {merged}")
    return list(merged.values())


def rerank_chunks(query: str, chunks: list[dict], model) -> list[tuple[Any, Any]] | list[Any]:
    """
    Uses an LLM to rerank retrieved chunks by relevance to the query.

    The chunks are presented to the model in a structured prompt, and the model
    is asked to assign numerical relevance scores. The scores are returned as JSON
    and applied to reorder the chunks.

    Args:
        query (str): The user’s query.
        chunks (list[dict]): Candidate chunks to be reranked.
        model: The LLM model instance used for reranking.

    Returns:
        list[dict]: The chunks sorted by descending model-assigned relevance scores.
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
    logger_info.info(f'[DEBUG] Rerank scores: {scores}')

    scored = []

    for chunk in scores['passages']:
        scored.append((chunk['score'], chunk['content']))

    return [(s, c) for s, c in sorted(scored, key=lambda x: x[0], reverse=True)]


def rerank_with_ensemble(query, cosine_results, exact_results, model, top_k=5):
    """
    Applies ensemble scoring and LLM reranking to produce final ranked chunks.

    Cosine and exact results are normalized and merged using weighted ensemble scoring.
    The top candidates are then overfetched and reranked with an LLM for refined ordering.

    Args:
        query (str): The user’s query.
        cosine_results (list[dict]): Cosine similarity search results.
        exact_results (list[dict]): Exact match search results.
        model: The LLM model instance used for reranking.
        top_k (int, optional): Number of final results to return. Defaults to 5.

    Returns:
        list[dict]: Final reranked chunks.
    """
    logger_info.info(f"[DEBUG]\n\n\n\n get into rerank_with_ensemble")
    # normalize
    exact_results = normalize_scores(exact_results)
    # merge
    combined = merge_results(cosine_results, exact_results)
    # sort
    combined_sorted = sorted(combined, key=lambda x: x["final_score"], reverse=True)
    logger_info.info(f"[DEBUG!!!!!] Merged hits: {combined_sorted}")
    # overfetch + rerank with LLM
    overfetch = combined_sorted[: top_k * RetrievalConfig.RERANK_OVERFETCH_MULTIPLIER]
    logger_info.info(f"[DEBUG!!!!!] Overfetching {overfetch} for rerank")
    reranked = rerank_chunks(query, overfetch, model)
    return reranked[:top_k]


def retrieve_context(user_input: str, top_k: int = 5) -> list[str]:
    """
    Retrieves relevant document chunks using semantic similarity, exact match, and reranking.

    The input is first processed with a Named Entity Recognition (NER) pipeline to mask entities.
    Both cosine similarity and exact match retrieval are performed and merged into an ensemble score.
    If the results are weak, the query may be rewritten (up to a max number of attempts).
    Finally, the merged results are reranked with an LLM for optimal ordering.

    Args:
        user_input (str): The user’s query or message.
        top_k (int, optional): Number of final chunks to return. Defaults to 5.

    Returns:
        list[str]: List of retrieved and reranked context chunks.
    """
    try:
        processor = EntityProcessor()
        ner_result = processor.retrieve_and_mask_entities(user_input)
        masked_input = ner_result["masked_text"]

        searcher = DocumentSearcher(DocumentsRepository())
        cosine_results = searcher.search_cosine(
            masked_input, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
        )
        exact_results = searcher.search_exact(
            user_input, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
        )

        model = st.session_state.models.get("low_temp")

        logger_info.info(f"[retriever] Cosine hits: {cosine_results}")
        logger_info.info(f"[retriever] Exact hits: {exact_results}")

        # Ensemble + initial rerank, with query rewrites if low-confidence
        attempts = 0
        current_query = user_input
        final_results = []
        while attempts <= RetrievalConfig.MAX_REWRITES:
            final_results = rerank_with_ensemble(
                current_query, cosine_results, exact_results, model, top_k
            )
            logger_info.info(f"[FINAL DEBUG]: {final_results}")
            if (
                final_results
                and final_results[0][0]
                >= RetrievalConfig.LOW_CONF_THRESHOLD
            ):
                break
            if attempts == RetrievalConfig.MAX_REWRITES:
                break
            # Rewrite query and try again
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

        # Debug logs
        logger_info.info(f"[retriever] Original: {user_input}")
        logger_info.info(f"[retriever] Masked: {masked_input}")
        if ner_result["entities"]:
            logger_info.info(
                "[retriever] Entities: "
                + ", ".join(
                    f"{e['text']} ({e['type']})" for e in ner_result["entities"]
                )
            )

        logger_info.info(f"[retriever] {final_results}")

        # for idx, r in enumerate(final_results, 1):
        #     logger_info.info(
        #         f"[retriever] Rank {idx}: {r['final_score']:.3f} | {r['content'][:80]}..."
        #     )

        return [r[1] for r in final_results]

    except Exception as e:
        logger_error.error(f"[retriever] Exception: {e}", exc_info=True)
        return []
