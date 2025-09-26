import os, json, time
from statistics import mean
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

from deepeval.test_case import LLMTestCase
from deepeval.metrics import (
    FaithfulnessMetric,
    AnswerRelevancyMetric,
    ContextualPrecisionMetric,
    ContextualRecallMetric,
    ContextualRelevancyMetric,
)

from app import PERSONA_CONFIG
from scripts.vector_store.retriever import retrieve_context
from utils.chat_utils import process_question, init_chatbot
from utils.prompt_builder import build_prompt
from utils.prompt_utils import Persona, generate_system_prompt, Domain

# ================== 0) CONFIG ======================
DATA_PATH = "insurance_questions.jsonl"
OUTPUT_PATH = "insurance_eval.json"
EVAL_MODEL = "gpt-4o-mini"
TOP_K = 5

THRESHOLDS = {
    "faithfulness": 0.70,
    "context_precision": 0.70,
    "context_recall": 0.70,
    "context_relevancy": 0.70,
    "answer_relevancy": 0.70,
}

# ================== 1) RAG PIPELINE =======================
def rag_pipeline(question: str, top_k: int = TOP_K, models: dict = None) -> Dict[str, Any]:
    """
    Executes the Retrieval-Augmented Generation (RAG) pipeline for a given question.

    Args:
        question (str): User input question.
        top_k (int, optional): Number of top contexts to retrieve.
        models (dict, optional): Dictionary of model instances used for inference.

    Returns:
        Dict[str, Any]: Dictionary containing the question, retrieved contexts,
                        final prompt, and the model's answer.
    """
    # Retrieve relevant contexts
    contexts: List[str] = retrieve_context(question, top_k)

    # Generate system prompt (persona, tone, and domain specific)
    system_prompt: str = generate_system_prompt(
        persona=Persona.POLICYHOLDER,
        tone=PERSONA_CONFIG[Persona.POLICYHOLDER]["tone"],
        domain=Domain.INSURANCE_DOMAIN_PROMPT,
    )

    # Build final prompt (contexts + question + system instructions)
    prompt: str = build_prompt(contexts, question, system_prompt=system_prompt)

    # Get the model's answer
    answer: str = process_question(
        question,
        models=models,
        system_prompt=prompt,
        messages=[],
    )
    print(f"GPT Answer: {answer}")
    return {
        "question": question,
        "contexts": contexts,
        "prompt": prompt,
        "answer": answer,
    }


# ================== 2) DATA MODEL =======================
@dataclass
class CaseResult:
    """
    Data structure to store the evaluation results of a single test case.
    """
    id: Optional[str]
    question: str
    expected_answer: Optional[str]
    answer: str
    contexts: List[str]
    faithfulness_score: float
    faithfulness_reason: str
    ctx_precision_score: float
    ctx_precision_reason: str
    ctx_recall_score: float
    ctx_recall_reason: str
    ctx_relevancy_score: float
    ctx_relevancy_reason: str
    ans_relevancy_score: float
    ans_relevancy_reason: str
    latency_s: float


# ================== 3) EVALUATE ONE CASE ==================
def evaluate_one(
    question: str,
    expected_answer: Optional[str],
    *,
    eval_model: str,
    thresholds: Dict[str, float],
    top_k: int,
    qid: Optional[str] = None,
    models: dict = None,
) -> CaseResult:
    """
    Evaluates the RAG pipeline on a single question.

    Args:
        question (str): The user question.
        expected_answer (str, optional): The expected answer, if available.
        eval_model (str): The model used for evaluation.
        thresholds (dict): Threshold values for evaluation metrics.
        top_k (int): Number of contexts to retrieve.
        qid (str, optional): ID of the question.
        models (dict, optional): Dictionary of models for generating answers.

    Returns:
        CaseResult: An object containing evaluation scores, reasons, and latency.
    """
    # Measure execution latency
    t0 = time.monotonic()
    result = rag_pipeline(question, top_k=top_k, models=models)
    latency = time.monotonic() - t0

    answer = result["answer"]
    contexts = result["contexts"]

    # Build test case for evaluation
    tc = LLMTestCase(
        input=question,
        actual_output=answer,
        retrieval_context=contexts,
        expected_output=expected_answer,
    )

    # Define evaluation metrics
    faith = FaithfulnessMetric(model=eval_model, threshold=thresholds["faithfulness"], include_reason=True)
    cprec = ContextualPrecisionMetric(model=eval_model, threshold=thresholds["context_precision"], include_reason=True)
    crec = ContextualRecallMetric(model=eval_model, threshold=thresholds["context_recall"], include_reason=True)
    crel = ContextualRelevancyMetric(model=eval_model, threshold=thresholds["context_relevancy"], include_reason=True)
    arel = AnswerRelevancyMetric(model=eval_model, threshold=thresholds["answer_relevancy"], include_reason=True)

    # Run evaluation
    faith.measure(tc)
    cprec.measure(tc)
    crec.measure(tc)
    crel.measure(tc)
    arel.measure(tc)

    # Return structured results
    return CaseResult(
        id=qid,
        question=question,
        expected_answer=expected_answer,
        answer=answer,
        contexts=contexts,
        faithfulness_score=float(faith.score or 0.0),
        faithfulness_reason=str(faith.reason or ""),
        ctx_precision_score=float(cprec.score or 0.0),
        ctx_precision_reason=str(cprec.reason or ""),
        ctx_recall_score=float(crec.score or 0.0),
        ctx_recall_reason=str(crec.reason or ""),
        ctx_relevancy_score=float(crel.score or 0.0),
        ctx_relevancy_reason=str(crel.reason or ""),
        ans_relevancy_score=float(arel.score or 0.0),
        ans_relevancy_reason=str(arel.reason or ""),
        latency_s=latency,
    )


# ================== 4) LOAD DATA ======================
def load_questions_jsonl(path: str) -> List[Dict[str, Any]]:
    """
    Loads user questions from a `.jsonl` file.

    Args:
        path (str): Path to the JSON Lines file.

    Returns:
        List[Dict[str, Any]]: A list of dictionaries containing questions
                              and optional expected answers.
    """
    rows: List[Dict[str, Any]] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:  # skip empty lines
                continue
            obj = json.loads(line)
            if "question" in obj:
                rows.append({
                    "id": obj.get("id"),
                    "question": obj["question"],
                    "expected_answer": obj.get("expected_answer"),
                })
    return rows


# ================== 5) AGGREGATE RESULTS ====================
def aggregate(results: List[CaseResult]) -> Dict[str, Any]:
    """
    Aggregates evaluation results by computing average scores.

    Args:
        results (List[CaseResult]): List of individual case results.

    Returns:
        Dict[str, Any]: Dictionary containing averages for each metric.
    """
    n = max(1, len(results))

    def arr(attr): return [getattr(r, attr) for r in results]

    return {
        "count": n,
        "faithfulness_avg": round(mean(arr("faithfulness_score")), 4),
        "context_precision_avg": round(mean(arr("ctx_precision_score")), 4),
        "context_recall_avg": round(mean(arr("ctx_recall_score")), 4),
        "context_relevancy_avg": round(mean(arr("ctx_relevancy_score")), 4),
        "answer_relevancy_avg": round(mean(arr("ans_relevancy_score")), 4),
        "latency_avg_s": round(mean(arr("latency_s")), 3),
    }


def save_json(results: List[CaseResult], summary: Dict[str, Any], out_path: str):
    """
    Saves the evaluation results and summary into a JSON file.

    Args:
        results (List[CaseResult]): List of evaluation results.
        summary (Dict[str, Any]): Summary dictionary with averages.
        out_path (str): Output file path.
    """
    payload = {
        "summary": summary,
        "cases": [r.__dict__ for r in results],
    }
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"[OK] Saved: {out_path}")


# ================== 6) MAIN ==========================
def main():
    """
    Orchestrates the evaluation pipeline:
    - Loads test questions
    - Initializes chatbot models
    - Runs evaluation for each case
    - Aggregates results
    - Saves output to JSON
    """
    load_dotenv(override=True)
    
    # Load dataset
    questions = load_questions_jsonl(DATA_PATH)

    # Initialize chatbot models
    models = {
        "basic": init_chatbot(),
        "low_temp": init_chatbot(place="low_temp")
    }

    # Run evaluation for all cases
    results: List[CaseResult] = []
    for row in questions:
        res = evaluate_one(
            row["question"],
            row.get("expected_answer"),
            eval_model=EVAL_MODEL,
            thresholds=THRESHOLDS,
            top_k=TOP_K,
            qid=row.get("id"),
            models=models,
        )
        results.append(res)

    # Aggregate results and save
    summary = aggregate(results)
    save_json(results, summary, OUTPUT_PATH)
    print(f"[INFO] Summary: {summary}")


if __name__ == "__main__":
    main()
