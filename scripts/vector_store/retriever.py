from scripts.vector_store.search import DocumentSearcher, EntityProcessor
from scripts.vector_store.document_repository import DocumentsRepository
from config.config import LoggerConfig, RetrievalConfig
from utils.logging_setup import get_loggers
from utils.prompt_utils import rewrite_prompt, reranking_prompt
import streamlit as st


logger_info, logger_error = get_loggers(LoggerConfig())


def rewrite_query(original_query: str, model) -> str:
    """Use LLM to rewrite a query into a more search-friendly form."""
    if not model:
        return original_query  # fallback

    prompt = rewrite_prompt(original_query)
    response = model.responses.create(
        model=model.model_name,
        input=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_output_tokens=50,
    )
    return response.output_text.strip()


def normalize_scores(exact_results: list[dict]) -> list[dict]:
    if not exact_results:  # handle empty case
        return []
    max_score = max(r["score"] for r in exact_results) or 1
    for r in exact_results:
        r["norm_score"] = r["score"] / max_score
    return exact_results


def merge_results(cosine_results, exact_results, w_cos=0.3, w_ex=0.7):
    merged = {}
    # cosine
    for r in cosine_results:
        merged[r["id"]] = {
            "content": r["content"],
            "cos_score": r["score"],
            "ex_score": 0.0,
        }
    # exact
    for r in exact_results:
        if r["id"] in merged:
            merged[r["id"]]["ex_score"] = r["norm_score"]
        else:
            merged[r["id"]] = {
                "content": r["content"],
                "cos_score": 0.0,
                "ex_score": r["norm_score"],
            }
    # weighted score
    for m in merged.values():
        m["final_score"] = w_cos * m["cos_score"] + w_ex * m["ex_score"]
    return list(merged.values())


def rerank_chunks(query: str, chunks: list[dict], model) -> list[dict]:
    """Use LLM to rerank retrieved chunks by relevance (structured JSON output)."""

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
        max_output_tokens=500,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "rerank_scores",
                "schema": {
                    "type": "object",
                    "patternProperties": {
                        "^[0-9]+$": { "type": "number" }
                    },
                    "additionalProperties": False
                }
            }
        }
    )

    scores = response.output_parsed  # already a Python dict!

    scored = []
    for i, chunk in enumerate(chunks, start=1):
        score = float(scores.get(str(i), 0.0))
        scored.append((score, chunk))

    return [c for _, c in sorted(scored, key=lambda x: x[0], reverse=True)]

 


def rerank_with_ensemble(query, cosine_results, exact_results, model, top_k=5):
    # normalize
    exact_results = normalize_scores(exact_results)
    # merge
    combined = merge_results(cosine_results, exact_results)
    # sort
    combined_sorted = sorted(combined, key=lambda x: x["final_score"], reverse=True)
    # overfetch + rerank with LLM
    overfetch = combined_sorted[: top_k * 2]
    reranked = rerank_chunks(query, overfetch, model)
    return reranked[:top_k]


def retrieve_context(user_input: str, top_k: int = 5) -> list[str]:
    """_summary_
    Retrieves relevant document chunks using semantic similarity after applying NER.

    The input question is first processed using a Named Entity Recognition pipeline to
    identify and optionally mask entities. Then, a cosine similarity search is performed
    to find the most semantically relevant chunks.

    Args:
        user_input (str): The user's query or message.
        top_k (int, optional): Number of chunks to retrieve. Defaults to 5.

    Returns:
        list[str]: List of retrieved context chunks.
    """

    try:
        # Place any code that might raise exceptions here if needed
        processor = EntityProcessor()
        ner_result = processor.retrieve_and_mask_entities(user_input)
        masked_input = ner_result["masked_text"]

        searcher = DocumentSearcher(DocumentsRepository())
        cosine_results = searcher.search_cosine(user_input, top_k * 3)
        exact_results = searcher.search_exact(user_input, top_k * 3)

        model = st.session_state.models.get("low_temp")

        logger_info.info(f"[retriever] Cosine hits: {cosine_results}")
        logger_info.info(f"[retriever] Exact hits: {exact_results}")


        # Ensemble + initial rerank, with up to 3 query rewrites if low-confidence
        max_rewrites = 3
        attempts = 0
        current_query = user_input
        final_results = []
        while attempts <= max_rewrites:
            final_results = rerank_with_ensemble(
                current_query, cosine_results, exact_results, model, top_k
            )
            if final_results and final_results[0]["final_score"] >= RetrievalConfig.LOW_CONF_THRESHOLD:
                break
            if attempts == max_rewrites:
                break
            # Rewrite query and try again
            rewritten = rewrite_query(current_query, model)
            logger_info.info(f"[retriever] Triggered query rewrite → {rewritten}")
            current_query = rewritten
            cosine_results = searcher.search_cosine(current_query, top_k * 3)
            exact_results = searcher.search_exact(current_query, top_k * 3)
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

        for idx, r in enumerate(final_results, 1):
            logger_info.info("AAAA")
            logger_info.info(
                f"[retriever] Rank {idx}: {r['final_score']:.3f} | {r['content'][:80]}..."
            )

        return [r["content"] for r in final_results]

    except Exception as e:
        logger_error.error(f"[retriever] Exception: {e}", exc_info=True)
        return []
