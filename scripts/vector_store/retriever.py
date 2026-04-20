from typing import Any
from dataclasses import dataclass

from scripts.vector_store.search import DocumentSearcher
from config.config import LoggerConfig, RetrievalConfig
from utils.logging_setup import get_loggers
from utils.prompt_utils import rewrite_prompt, reranking_prompt
from pydantic import BaseModel, ValidationError
from services.llm_service import get_llm_service
import openai


def _get_module_loggers():
    return get_loggers(LoggerConfig())


class Reranked(BaseModel):
    """Model for a single reranked passage returned by the LLM."""

    content: str
    score: float


class RerankedList(BaseModel):
    """List model used for validating JSON output from LLM reranker."""

    passages: list[Reranked]


@dataclass(frozen=True)
class RetrievalDeps:
    ner_model: Any
    rerank_model: Any
    searcher: DocumentSearcher


def rewrite_query(original_query: str, model) -> str:
    """
    Rewrites a user query into a more search-friendly form using the centralized LLM service.

    Args:
        original_query (str): The user’s original query.

    Returns:
        str: The rewritten query, or the original query on failure.
    """
    logger_info, logger_error = _get_module_loggers()
    prompt = rewrite_prompt(original_query)
    logger_info.info(f"[rewrite_query] Prompt sent for rewrite: {prompt}")
    llm_service = get_llm_service()

    try:
        response = llm_service.chat(
            messages=[{"role": "user", "content": prompt}],
            temperature=RetrievalConfig.REWRITE_TEMPERATURE,
            max_output_tokens=RetrievalConfig.REWRITE_MAX_OUTPUT_TOKENS,
        )

        rewritten = (response.output_text or "").strip()
        if not rewritten:
            logger_info.info(
                "[rewrite_query] Empty rewrite received, returning original query."
            )
            return original_query

        logger_info.info(f"[rewrite_query] Rewritten query: {rewritten}")
        return rewritten

    except Exception as e:
        logger_error.error(f"[rewrite_query] Rewrite failed: {e}", exc_info=True)
        return original_query


def normalize_scores(exact_results: list[dict]) -> list[dict]:
    """
    Normalizes integer-based exact match scores to [0, 1].

    Args:
        exact_results (list[dict]): Results with raw match counts.

    Returns:
        list[dict]: Normalized results.
    """
    logger_info, logger_error = _get_module_loggers()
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
    w_ex=RetrievalConfig.EXACT_WEIGHT,
) -> list[dict]:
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
    logger_info, logger_error = _get_module_loggers()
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


def rerank_chunks(query: str, chunks: list[dict]) -> list[tuple[float, dict]]:
    """
    Uses an LLM to rerank retrieved chunks by relevance to the query.
    Stable version using Structured Outputs (responses.parse with Pydantic).
    - Keeps logging for observability.
    - Maps passages returned by the LLM back to the original chunk dicts.
    - Falls back to ensemble ordering if parsing fails or no matches are found.

    Args:
        query (str): The user’s query.
        chunks (list[dict]): Candidate chunks to be reranked.
        model: The LLM model instance used for reranking (must support responses.parse).

    Returns:
        list[tuple[float, dict]]: (score, chunk_dict) sorted desc by score.
    """
    logger_info, logger_error = _get_module_loggers()
    if not chunks:
        logger_info.info("[rerank_chunks] No chunks to rerank.")
        return []

    chunk_texts = "\n".join(
        f"[{i}] {chunk.get('content','')[:800]}"
        for i, chunk in enumerate(chunks, start=1)
    )
    prompt = reranking_prompt(query, chunk_texts)
    logger_info.info(
        f"[rerank_chunks] Prompt sent to LLM (first 250 chars): {prompt[:250]}..."
    )
    llm_service = get_llm_service()

    try:
        response = llm_service.parse_structured(
            messages=[{"role": "user", "content": prompt}],
            text_format=RerankedList,
            temperature=0.0,
            max_output_tokens=RetrievalConfig.RERANK_MAX_OUTPUT_TOKENS,
        )

        parsed: RerankedList = response.output_parsed
        passages: list[Reranked] = parsed.passages or []
        logger_info.info(
            f"[rerank_chunks] Parsed {len(passages)} passages from LLM structured output."
        )

        def normalize(text: str) -> str:
            return " ".join((text or "").lower().split())

        PREFIX = 120
        bucket: dict[str, list[dict]] = {}
        for ch in chunks:
            key = normalize(ch.get("content", "")[:PREFIX])
            bucket.setdefault(key, []).append(ch)

        scored: list[tuple[float, dict]] = []
        used_ids = set()

        for p in passages:
            key = normalize(p.content[:PREFIX])
            candidates = bucket.get(key, [])
            # choose first unmatched candidate
            chosen = None
            for cand in candidates:
                cid = cand.get("chunk_id")
                if cid is None or cid not in used_ids:
                    chosen = cand
                    if cid is not None:
                        used_ids.add(cid)
                    break
            if chosen is None and candidates:
                chosen = candidates[0]
            if chosen is not None:
                scored.append((float(p.score or 0.0), chosen))

        if not scored:
            logger_error.error(
                "[rerank_chunks] No passages mapped back to chunks. Falling back to ensemble order."
            )
            scored = [(c.get("final_score", 0.0), c) for c in chunks]

        logger_info.info(
            f"[rerank_chunks] Generated scored list: {[(s, len(c.get('content',''))) for s, c in scored]}"
        )
        return sorted(scored, key=lambda x: x[0], reverse=True)

    except (openai.RateLimitError, openai.APIConnectionError) as e:
        logger_error.error(
            f"[rerank_chunks] Transient OpenAI error during rerank: {e}",
            exc_info=True,
        )
        fallback = [(c.get("final_score", 0.0), c) for c in chunks]
        logger_info.info(
            f"[rerank_chunks] Fallback ensemble produced {len(fallback)} items."
        )
        return sorted(fallback, key=lambda x: x[0], reverse=True)
    except openai.BadRequestError as e:
        logger_error.error(
            f"[rerank_chunks] Invalid OpenAI request during rerank: {e}",
            exc_info=True,
        )
        fallback = [(c.get("final_score", 0.0), c) for c in chunks]
        logger_info.info(
            f"[rerank_chunks] Fallback ensemble produced {len(fallback)} items."
        )
        return sorted(fallback, key=lambda x: x[0], reverse=True)
    except openai.APIError as e:
        logger_error.error(
            f"[rerank_chunks] OpenAI API error during rerank: {e}",
            exc_info=True,
        )
        fallback = [(c.get("final_score", 0.0), c) for c in chunks]
        logger_info.info(
            f"[rerank_chunks] Fallback ensemble produced {len(fallback)} items."
        )
        return sorted(fallback, key=lambda x: x[0], reverse=True)
    except (ValidationError, AttributeError, IndexError, TypeError, ValueError) as e:
        logger_error.error(
            f"[rerank_chunks] Structured parsing/validation failed: {e}",
            exc_info=True,
        )
        fallback = [(c.get("final_score", 0.0), c) for c in chunks]
        logger_info.info(
            f"[rerank_chunks] Fallback ensemble produced {len(fallback)} items."
        )
        return sorted(fallback, key=lambda x: x[0], reverse=True)


def rerank_with_ensemble(query, cosine_results, exact_results, top_k=5):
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
    logger_info, logger_error = _get_module_loggers()
    logger_info.info(f"[rerank_with_ensemble] Starting rerank for query: {query}")
    exact_results = normalize_scores(exact_results)
    combined = merge_results(cosine_results, exact_results)
    combined_sorted = sorted(combined, key=lambda x: x["final_score"], reverse=True)
    overfetch = combined_sorted[: top_k * RetrievalConfig.RERANK_OVERFETCH_MULTIPLIER]
    reranked = rerank_chunks(query, overfetch)
    logger_info.info(
        f"[rerank_with_ensemble] Finished rerank for {len(reranked)} chunks."
    )
    return reranked[:top_k]


def retrieve_context(user_input: str, deps: RetrievalDeps, top_k: int = 5) -> list[dict]:
    """
    Retrieves relevant document chunks using semantic similarity, exact match,
    and LLM reranking for optimal ordering.

    Args:
        user_input (str): The user's input question.
        deps (RetrievalDeps): Retrieval dependencies.
        top_k (int): Number of top results to retrieve.

    Returns:
        list[dict]: Reranked chunks with metadata and scores.
    """
    logger_info, logger_error = _get_module_loggers()
    try:
        ner_result = deps.ner_model.retrieve_and_mask_entities(user_input)
        masked_input = ner_result["masked_text"]

        cosine_results = deps.searcher.search_cosine(
            masked_input, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
        )

        logger_info.info(f"[retrieve_context] NER Result: {ner_result}")
        logger_info.info(f"[retrieve_context] Cosine hits: {len(cosine_results)}")

        exact_results = []
        for entity in ner_result["entities"]:
            exact_list = deps.searcher.search_exact(
                entity["text"], top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
            )
            exact_results.extend(exact_list)

        logger_info.info(f"[retrieve_context] Exact hits: {len(exact_results)}")

        attempts, current_query, final_results = 0, user_input, []

        while attempts <= RetrievalConfig.MAX_REWRITES:
            logger_info.info(f"[retrieve_context] Rerank attempt {attempts + 1}")

            final_results = rerank_with_ensemble(
                current_query,
                cosine_results,
                exact_results,
                deps.rerank_model,
                top_k,
            )

            if (
                final_results
                and final_results[0][0] >= RetrievalConfig.LOW_CONF_THRESHOLD
            ):
                break

            if attempts == RetrievalConfig.MAX_REWRITES:
                break

            rewritten = rewrite_query(current_query, deps.rerank_model)
            logger_info.info(f"[retrieve_context] Query rewritten → {rewritten}")
            current_query = rewritten

            cosine_results = deps.searcher.search_cosine(
                current_query, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
            )
            exact_results = deps.searcher.search_exact(
                current_query, top_k * RetrievalConfig.OVERFETCH_MULTIPLIER
            )
            attempts += 1

        results = []
        for score, chunk in final_results:
            if isinstance(chunk, dict):
                results.append(
                    {
                        "content": chunk.get("content", ""),
                        "document_source": chunk.get("document_source", "Unknown"),
                        "chunk_id": chunk.get("chunk_id", None),
                        "chunk_metadata": chunk.get("chunk_metadata", {}),
                        "cosine_score": chunk.get("cosine_score", None),
                        "ensemble_score": chunk.get("final_score", None),
                        "rerank_score": score,
                    }
                )
            else:
                results.append(
                    {
                        "content": str(chunk),
                        "document_source": "Unknown",
                        "chunk_id": None,
                        "chunk_metadata": {},
                        "cosine_score": None,
                        "ensemble_score": None,
                        "rerank_score": score,
                    }
                )

        logger_info.info(f"[retrieve_context] Returning {len(results)} final results.")
        return results

    except (openai.RateLimitError, openai.APIConnectionError) as e:
        logger_error.error(
            f"[retriever] Transient OpenAI error while retrieving context: {e}",
            exc_info=True,
        )
        return []
    except openai.BadRequestError as e:
        logger_error.error(
            f"[retriever] Invalid OpenAI request while retrieving context: {e}",
            exc_info=True,
        )
        return []
    except openai.APIError as e:
        logger_error.error(
            f"[retriever] OpenAI API error while retrieving context: {e}",
            exc_info=True,
        )
        return []
    except KeyError as e:
        logger_error.error(
            f"[retriever] Missing expected key in retrieval pipeline state/data: {e}",
            exc_info=True,
        )
        return []
    except (AttributeError, RuntimeError, TypeError, ValueError, ValidationError) as e:
        logger_error.error(f"[retriever] Retrieval pipeline error: {e}", exc_info=True)
        return []
