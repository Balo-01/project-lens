import os, json, time, argparse
import sys
from pathlib import Path
from statistics import mean
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from config.settings import AppSettings, load_settings
from services.llm_service import setup_llm_service
from utils.openai_monitor import setup_openai_monitor

PROJECT_ROOT = Path(__file__).resolve().parents[2] 
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT)) 

from config.paths import ENV_FILE

from deepeval.test_case import LLMTestCase
from deepeval.metrics import (
    FaithfulnessMetric,
    AnswerRelevancyMetric,
    ContextualPrecisionMetric,
    ContextualRecallMetric,
    ContextualRelevancyMetric,
)

from scripts.vector_store.retriever import RetrievalDeps, retrieve_context
from scripts.vector_store.database import Database
from scripts.vector_store.document_repository import DocumentsRepository
from utils.chat_utils import process_question, init_chatbot
from utils.prompt_builder import build_prompt
from utils.prompt_utils import Persona, Tone, generate_system_prompt, Domain
from utils.logging_setup import get_loggers

from scripts.vector_store.search import EntityProcessor, DocumentSearcher



# ================== 0) CONFIG ======================
from config.config import LoggerConfig, RagevalConfig

def _get_module_loggers():
    return get_loggers(LoggerConfig())

OUTPUT_PATH = RagevalConfig.OUTPUT_PATH
EVAL_MODEL = RagevalConfig.EVAL_MODEL
TOP_K = RagevalConfig.TOP_K
THRESHOLDS = RagevalConfig.THRESHOLDS

_PERSONA_TONES = {
    Persona.POLICYHOLDER: Tone.POLICYHOLDER_USER_TONE,
    Persona.PROSPECT: Tone.PROSPECT_USER_TONE,
    Persona.BROKER: Tone.BROKER_USER_TONE,
}


# ================== 1) RAG PIPELINE =======================
def rag_pipeline(
    question: str,
    persona: Persona,
    top_k: int = TOP_K,
    models: dict = None,
    retrieval_deps=None
) -> Dict[str, Any]:
    """
    Executes the Retrieval-Augmented Generation (RAG) pipeline for a given question.

    Args:
        question (str): User input question.
        persona (Persona): Persona enum (POLICYHOLDER, PROSPECT, BROKER).
        top_k (int, optional): Number of top contexts to retrieve.
        models (dict, optional): Dictionary of model instances used for inference.

    Returns:
        Dict[str, Any]: Dictionary containing the question, retrieved contexts,
                        final prompt, and the model's answer.
    """
    # Retrieve relevant contexts
    contexts: List[str] = retrieve_context(question, retrieval_deps, top_k)

    # Generate system prompt based on persona
    system_prompt: str = generate_system_prompt(
        persona=persona,
        tone=_PERSONA_TONES[persona],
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
    info_logger, _ = _get_module_loggers()
    info_logger.info(f"GPT Answer: {answer}")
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
    persona: Persona,
    qid: Optional[str] = None,
    models: dict = None,
    retrieval_deps=None,
) -> CaseResult:
    """
    Evaluates the RAG pipeline on a single question.

    Args:
        question (str): The user question.
        expected_answer (str, optional): The expected answer, if available.
        eval_model (str): The model used for evaluation.
        thresholds (dict): Threshold values for evaluation metrics.
        top_k (int): Number of contexts to retrieve.
        persona (Persona): Persona enum used for generating the system prompt.
        qid (str, optional): ID of the question.
        models (dict, optional): Dictionary of models for generating answers.

    Returns:
        CaseResult: An object containing evaluation scores, reasons, and latency.
    """
    # Measure execution latency
    t0 = time.monotonic()
    result = rag_pipeline(
        question,
        persona=persona,
        top_k=top_k,
        models=models,
        retrieval_deps=retrieval_deps,
    )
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


def save_json(results: List[CaseResult], summary: Dict[str, Any], out_path: str) -> None:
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
    info_logger, _ = _get_module_loggers()
    info_logger.info(f"[OK] Saved: {out_path}")


# ================== 6) MAIN ==========================
def main(data_path: str, persona: Persona, settings: AppSettings):
    """
    Orchestrates the evaluation pipeline:
    - Loads test questions from the given file path
    - Initializes chatbot models
    - Runs evaluation for each case with the chosen persona
    - Aggregates results
    - Saves output to JSON
    """
    setup_openai_monitor()
    setup_llm_service(settings)
    Database.configure(settings.database)

    # Load dataset from provided path
    questions = load_questions_jsonl(data_path)

    # Initialize chatbot models
    models = {
        "basic": init_chatbot(api_key=settings.openai.api_key),
        "low_temp": init_chatbot(
            place="low_temp",
            api_key=settings.openai.api_key,
        )
    }

    ner_model = EntityProcessor()
    retrieval_deps = RetrievalDeps(
        ner_model=ner_model,
        rerank_model=models["low_temp"],
        searcher=DocumentSearcher(DocumentsRepository()),
    )

    # Run evaluation for all cases
    results: List[CaseResult] = []
    for row in questions:
        res = evaluate_one(
            row["question"],
            row.get("expected_answer"),
            eval_model=EVAL_MODEL,
            thresholds=THRESHOLDS,
            top_k=TOP_K,
            persona=persona,
            qid=row.get("id"),
            models=models,
            retrieval_deps=retrieval_deps,
        )
        results.append(res)

    # Aggregate results and save
    summary = aggregate(results)
    save_json(results, summary, OUTPUT_PATH)
    info_logger, _ = _get_module_loggers()
    info_logger.info(f"[INFO] Summary: {summary}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run RAG evaluation")
    parser.add_argument(
        "--data_path",
        type=str,
        required=True,
        help="Path to the input JSONL file with test questions"
    )
    parser.add_argument(
        "--persona",
        type=str,
        choices=["policyholder", "prospect", "broker"],
        required=True,
        help="Persona to use: policyholder, prospect, broker"
    )
    args = parser.parse_args()

    persona_enum = getattr(Persona, args.persona.upper())
    main(data_path=args.data_path, persona=persona_enum, settings=load_settings())
