from scripts.vector_store.search import DocumentSearcher, EntityProcessor
from scripts.vector_store.document_repository import DocumentsRepository
from utils.chat_utils import answer_question
from config.config import LoggerConfig
from utils.logging_setup import get_loggers
import streamlit as st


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
    """Use LLM to rerank retrieved chunks by relevance."""
    scored = []
    for chunk in chunks:
        scoring_prompt = f"""
        Query: {query}
        Candidate passage: {chunk['content']}

        Score relevance from 0 (irrelevant) to 1 (highly relevant).
        Only return the number.
        """
        response = model.responses.create(
            model=model.model_name,
            input=[{"role": "user", "content": scoring_prompt}],
            temperature=0.0,
            max_output_tokens=10,
        )
        try:
            score = float(response.output_text.strip())
        except:
            score = 0.0
        scored.append((score, chunk))
    # Sort by descending score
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
    processor = EntityProcessor()
    ner_result = processor.retrieve_and_mask_entities(
        user_input
    )  # save_entities=True by default
    masked_input = ner_result["masked_text"]

    searcher = DocumentSearcher(DocumentsRepository())
    cosine_results = searcher.search_cosine(masked_input, top_k * 3)
    exact_results = searcher.search_exact(masked_input, top_k * 3)

    model = st.session_state.models.get("low_temp")

    final_results = rerank_with_ensemble(
        user_input, cosine_results, exact_results, model, top_k
    )

    # Debug logs
    print("🔎 NER masked input:", masked_input)
    for e in ner_result["entities"]:
        print(f" - {e['text']} ({e['type']})")
    for idx, r in enumerate(final_results, 1):
        print(f"Rank {idx} ({r['final_score']:.3f}): {r['content'][:80]}...")

    return [r["content"] for r in final_results]
