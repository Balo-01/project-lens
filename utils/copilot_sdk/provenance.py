from __future__ import annotations

from .models import ProvenanceLabel

MANUAL_ONLY_AGENT_IDS = {
    "projectlens-chatbot-evaluator",
    "projectlens-classifier-evaluator",
    "projectlens-agent-evaluator",
    "projectlens-system-evaluator",
}

PARTIAL_AGENT_IDS = {"projectlens-rag-evaluator"}
REPO_MEASURED_AGENT_IDS = {"projectlens-rag-evaluator"}
ROADMAP_KEYWORDS = {
    "living qa",
    "monitoring",
    "monitoring readiness",
    "scheduled drift",
    "drift monitoring",
}

NON_RUNTIME_KNOWLEDGE_PATHS = (
    ".github/repo-guides/",
    ".github/docs/evaluation-framework/",
    ".github/docs/staged-mirrors/",
)

RUNTIME_CORPUS_ROOT = "documents/"


def _contains_any(text: str, keywords: set[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def provenance_for_agent_ids(agent_ids: list[str], task: str = "") -> list[ProvenanceLabel]:
    labels: list[ProvenanceLabel] = []
    normalized_task = task.lower()

    if any(agent_id in REPO_MEASURED_AGENT_IDS for agent_id in agent_ids):
        labels.append(ProvenanceLabel.REPO_MEASURED)

    if any(agent_id in PARTIAL_AGENT_IDS for agent_id in agent_ids):
        labels.append(ProvenanceLabel.PARTIAL)

    if any(agent_id in MANUAL_ONLY_AGENT_IDS for agent_id in agent_ids):
        labels.append(ProvenanceLabel.MANUAL_SOURCE_MATERIAL)

    if _contains_any(normalized_task, ROADMAP_KEYWORDS):
        labels.append(ProvenanceLabel.ROADMAP)

    return labels


def boundary_warnings_for_agent_ids(agent_ids: list[str], task: str = "") -> list[str]:
    warnings: list[str] = []
    normalized_task = task.lower()

    if any(agent_id in MANUAL_ONLY_AGENT_IDS for agent_id in agent_ids):
        warnings.append(
            "Selected evaluation tracks include manual/source-material only surfaces and must not be presented as repo-native automation."
        )
    if "projectlens-chatbot-evaluator" in agent_ids:
        warnings.append(
            "Chatbot evaluation is currently manual/source-material only: the repo does not ship a chatbot golden-set runner or automation lane."
        )
    if "projectlens-classifier-evaluator" in agent_ids:
        warnings.append(
            "Classifier evaluation is currently manual/source-material only: there is no checked-in classifier benchmark runner or artifact emitter."
        )
    if "projectlens-agent-evaluator" in agent_ids:
        warnings.append(
            "Agent-workflow evaluation is currently manual/source-material only: there is no checked-in agent golden-set runner, trace pack, or fault-injection harness."
        )
    if "projectlens-rag-evaluator" in agent_ids:
        warnings.append(
            "RAG evaluation is only partially automated: the local CLI is real, but the workflow-dispatch blueprint is not a complete runnable CI path."
        )
    if "projectlens-system-evaluator" in agent_ids:
        warnings.append(
            "System-level release framing is still a mixed-provenance roll-up: only the lightweight unit lane and local RAG CLI are repo-measured today."
        )
    if _contains_any(normalized_task, ROADMAP_KEYWORDS):
        warnings.append(
            "Living QA and monitoring requests remain roadmap-only until repo-owned aggregation workflows and recurring monitors exist."
        )
    return warnings


def corpus_boundary_warning() -> str:
    return (
        "The .github knowledge surfaces are maintainer/reference inputs, not the live application corpus. "
        f"Runtime ingestion still flows through top-level {RUNTIME_CORPUS_ROOT}."
    )
