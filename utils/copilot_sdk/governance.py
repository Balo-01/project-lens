from __future__ import annotations

from .models import GovernanceEvidence, GovernanceSummary, IssueDraft, ProvenanceLabel, RouteFamily, RoutingDecision
from .tools import IssueDraftParams, build_issue_draft

UNIT_TEST_SURFACE = ".github/workflows/unit-tests.yml"
RAG_EVAL_SURFACE = "scripts/RAG_eval/rag_eval.py"
RAG_EVAL_BLUEPRINT = ".github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml"
QUALITY_GATES_GUIDE = ".github/repo-guides/testing/quality-gates.md"
RELEASE_GOVERNANCE_GUIDE = ".github/repo-guides/release-governance.md"
PERFORMANCE_ANALYSIS_GUIDE = ".github/repo-guides/performance-analysis.md"

MANUAL_ONLY_AGENT_IDS = {
    "projectlens-chatbot-evaluator",
    "projectlens-classifier-evaluator",
    "projectlens-agent-evaluator",
    "projectlens-system-evaluator",
}


def _unique(items: list[str]) -> list[str]:
    ordered: list[str] = []
    seen: set[str] = set()
    for item in items:
        if item not in seen:
            ordered.append(item)
            seen.add(item)
    return ordered


def _build_evidence(decision: RoutingDecision) -> list[GovernanceEvidence]:
    evidence: list[GovernanceEvidence] = [
        GovernanceEvidence(
            label=ProvenanceLabel.REPO_MEASURED,
            summary="The lightweight unit-test lane is the clearest repo-measured governance signal available today.",
            source_paths=[UNIT_TEST_SURFACE],
        )
    ]

    if "projectlens-rag-evaluator" in decision.selected_agent_ids:
        evidence.append(
            GovernanceEvidence(
                label=ProvenanceLabel.REPO_MEASURED,
                summary="The local RAG CLI is a real checked-in evaluation surface, but it does not cover the broader release board alone.",
                source_paths=[RAG_EVAL_SURFACE],
            )
        )
        evidence.append(
            GovernanceEvidence(
                label=ProvenanceLabel.PARTIAL,
                summary="The documented workflow-dispatch lane is only a blueprint and remains partial, so it must not be presented as runnable release automation.",
                source_paths=[RAG_EVAL_BLUEPRINT],
            )
        )

    if any(agent_id in MANUAL_ONLY_AGENT_IDS for agent_id in decision.selected_agent_ids) or decision.family == RouteFamily.GOVERNANCE:
        evidence.append(
            GovernanceEvidence(
                label=ProvenanceLabel.MANUAL_SOURCE_MATERIAL,
                summary="Governance thresholds and current cross-module signals are documented repo guides distilled from source material, not a repo-computed release board.",
                source_paths=[QUALITY_GATES_GUIDE, RELEASE_GOVERNANCE_GUIDE, PERFORMANCE_ANALYSIS_GUIDE],
            )
        )

    if ProvenanceLabel.ROADMAP in decision.provenance_labels:
        evidence.append(
            GovernanceEvidence(
                label=ProvenanceLabel.ROADMAP,
                summary="Living QA and monitoring readiness remain roadmap-only until repo-owned recurring workflows exist.",
                source_paths=[QUALITY_GATES_GUIDE, RELEASE_GOVERNANCE_GUIDE],
            )
        )

    return evidence


def _release_readiness(decision: RoutingDecision) -> str:
    if decision.family == RouteFamily.GOVERNANCE or "projectlens-system-evaluator" in decision.selected_agent_ids:
        return "no-go"
    if any(
        label in decision.provenance_labels
        for label in (ProvenanceLabel.MANUAL_SOURCE_MATERIAL, ProvenanceLabel.PARTIAL, ProvenanceLabel.ROADMAP)
    ):
        return "manual-review-required"
    return "limited-repo-signal"


def _posture_summary(decision: RoutingDecision, release_readiness: str) -> str:
    if release_readiness == "no-go":
        return (
            "Repo-accurate governance posture remains NO-GO: only the lightweight unit-test lane and the local RAG CLI "
            "are repo-measured today, while broader chatbot, classifier, agent, and whole-system release evidence "
            "remains manual/source-material or partial."
        )
    if "projectlens-rag-evaluator" in decision.selected_agent_ids:
        return (
            "Repo-measured support is limited to lightweight unit tests and the local RAG CLI. "
            "Release framing still needs manual governance review because the broader release board is not repo-computed."
        )
    return (
        "This request can reuse repo-guides governance framing, but the repo does not expose a runnable release-governance "
        "workflow or automated roll-up for the affected surfaces."
    )


def _blockers(decision: RoutingDecision, release_readiness: str) -> list[str]:
    blockers = list(decision.warnings)

    if release_readiness == "no-go":
        blockers.append(
            "Whole-project release readiness stays NO-GO until module gates, end-to-end success, HITL, and monitoring are green with defensible evidence."
        )
    if any(agent_id in MANUAL_ONLY_AGENT_IDS for agent_id in decision.selected_agent_ids):
        blockers.append(
            "Selected specialist coverage depends on manual/source-material evidence, so the SDK output must remain explicit about imported signals and reviewer ownership."
        )
    if "projectlens-rag-evaluator" in decision.selected_agent_ids:
        blockers.append(
            "The RAG workflow-dispatch example is not a runnable release-governance lane and cannot stand in for broader system automation."
        )
    if ProvenanceLabel.ROADMAP in decision.provenance_labels:
        blockers.append("Monitoring and Living QA escalation remain roadmap items, not checked-in recurring automation.")

    blockers.append(
        "There is no checked-in release board, executive dashboard, or auto-escalation workflow that can replace manual governance review."
    )
    return _unique(blockers)


def _escalation_reason(release_readiness: str) -> str | None:
    if release_readiness == "no-go":
        return "System-level release readiness is still NO-GO and needs a governance-facing escalation draft with explicit blockers."
    if release_readiness == "manual-review-required":
        return "Repo-measured evidence is incomplete, so handoff to manual governance review should be drafted explicitly."
    return None


def _escalation_draft(task: str, posture_summary: str, blockers: list[str], evidence: list[GovernanceEvidence]) -> IssueDraft:
    evidence_paths = _unique(
        [path for entry in evidence for path in entry.source_paths]
    )
    blocker_lines = "\n".join(f"- {blocker}" for blocker in blockers)
    title_suffix = task.strip().rstrip(".")
    if len(title_suffix) > 72:
        title_suffix = f"{title_suffix[:69].rstrip()}..."

    return build_issue_draft(
        IssueDraftParams(
            template_id="evaluation-automation-gap",
            title=f"Governance escalation: {title_suffix}",
            current_state=f"{posture_summary}\n\n## Explicit blockers\n{blocker_lines}",
            desired_state=(
                "Keep governance outputs repo-accurate, preserve provenance labels, and close runnable evidence gaps "
                "without implying a release workflow that is not checked in."
            ),
            evidence=evidence_paths,
        )
    )


def build_governance_summary(task: str, decision: RoutingDecision, *, include_escalation_draft: bool = False) -> GovernanceSummary:
    evidence = _build_evidence(decision)
    release_readiness = _release_readiness(decision)
    posture_summary = _posture_summary(decision, release_readiness)
    blockers = _blockers(decision, release_readiness)
    escalation_reason = _escalation_reason(release_readiness)
    escalation_recommended = escalation_reason is not None

    escalation_draft = None
    if include_escalation_draft and escalation_recommended:
        escalation_draft = _escalation_draft(task, posture_summary, blockers, evidence)

    return GovernanceSummary(
        task=task,
        route_family=decision.family,
        preferred_agent_id=decision.preferred_agent_id,
        provenance_labels=decision.provenance_labels,
        release_readiness=release_readiness,
        posture_summary=posture_summary,
        evidence=evidence,
        blockers=blockers,
        escalation_recommended=escalation_recommended,
        escalation_reason=escalation_reason,
        escalation_draft=escalation_draft,
    )


def render_governance_summary(summary: GovernanceSummary) -> str:
    lines = [
        f"release_readiness: {summary.release_readiness}",
        f"preferred_agent: {summary.preferred_agent_id or 'none'}",
        f"provenance: {', '.join(label.value for label in summary.provenance_labels) or 'none'}",
        f"posture: {summary.posture_summary}",
        "evidence:",
    ]

    for entry in summary.evidence:
        paths = ", ".join(entry.source_paths) or "none"
        lines.append(f"- [{entry.label.value}] {entry.summary} ({paths})")

    lines.append("blockers:")
    for blocker in summary.blockers:
        lines.append(f"- {blocker}")

    lines.append(f"escalation_recommended: {'yes' if summary.escalation_recommended else 'no'}")
    if summary.escalation_reason:
        lines.append(f"escalation_reason: {summary.escalation_reason}")
    if summary.escalation_draft:
        lines.append(f"escalation_title: {summary.escalation_draft.title}")

    return "\n".join(lines)
