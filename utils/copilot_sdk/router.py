from __future__ import annotations

from .models import RouteFamily, RoutingDecision, SurfaceKind
from .provenance import boundary_warnings_for_agent_ids, corpus_boundary_warning, provenance_for_agent_ids
from .registry import KnowledgeBaseRegistry

DOC_KEYWORDS = {
    ".github/agents/",
    ".github/docs/",
    ".github/instructions/",
    ".github/prompts/",
    ".github/repo-guides/",
    "content_index",
    "customization",
    "repo-guides",
    "repo guides",
    "documentation",
    "docs",
    "readme",
    "content index",
    "developer guide",
    "evaluator guide",
    "onboarding",
    "navigation",
    "cross-reference",
    "cross reference",
    "discoverability",
    "markdown",
    "role guide",
}
CHANGE_SURFACE_KEYWORDS = {
    "change surface",
    "cross ownership",
    "impact map",
    "in scope",
    "map the likely",
    "ownership boundaries",
    "read-only scoping",
    "read only scoping",
    "triage",
    "what docs should change",
    "which docs should change",
}
NAVIGATION_KEYWORDS = {
    "content index",
    "cross-reference",
    "cross reference",
    "discoverability",
    "navigation",
    "onboarding",
    "role guide",
    "routing contract",
}
DEVELOPMENT_KEYWORDS = {
    "architecture summary",
    "development docs",
    "development process",
    "developer workflow",
    "environment configuration",
    "environment configurations",
    "implementation guide",
    "implementation guides",
    "repo structure",
    "repository structure",
    "setup",
    "workflow guidance",
}
EVALUATION_DOC_KEYWORDS = {
    "automation roadmap",
    "evaluation docs",
    "evaluation framework",
    "evidence model",
    "executability",
    "golden set",
    "golden sets",
    "provenance",
    "quality gates",
    "test data",
    "test-data access",
}
GOVERNANCE_DOC_KEYWORDS = {
    "go/no-go",
    "governance",
    "performance analysis",
    "release governance",
    "release readiness",
    "risk posture",
    "status summary",
    "threshold",
    "whole project metrics",
}

EVALUATION_KEYWORDS = {
    "evaluate",
    "evaluation",
    "rerun",
    "artifact",
    "evidence",
    "benchmark",
    "quality gate",
    "go/no-go",
    "go no go",
    "living qa",
    "system risk",
    "golden set",
    "release readiness",
    "scorecard",
}
RAG_KEYWORDS = {
    "rag",
    "retrieval",
    "grounding",
    "faithfulness",
    "citation",
    "embedding",
    "embeddings",
    "reranking",
    "reranker",
    "chunking",
    "corpus",
    "retrieved context",
    "attribution",
    "hallucination",
}
CHATBOT_KEYWORDS = {
    "chatbot",
    "prompt robustness",
    "prompt variant",
    "prompt variants",
    "prompt",
    "persona",
    "system prompt",
    "policy copy",
    "conversation flow",
    "conversation trace",
    "clarification",
    "multi-turn",
    "tone",
    "de-escalation",
    "adversarial",
    "jailbreak",
    "safety anchor",
    "recovery behavior",
}
CLASSIFIER_KEYWORDS = {
    "classifier",
    "label",
    "labels",
    "routing rule",
    "routing rules",
    "threshold",
    "thresholds",
    "training data",
    "confusion",
    "f1",
    "precision",
    "recall",
    "calibration",
    "fairness",
    "bias",
    "misroute",
    "confidence",
}
AGENT_KEYWORDS = {
    "agent workflow",
    "policy creation",
    "claim workflow",
    "claims workflow",
    "tool correctness",
    "tool parameter",
    "tool parameters",
    "api change",
    "api changes",
    "agent-graph",
    "approval logic",
    "hitl",
    "action log",
    "side effect",
    "side effects",
    "fault injection",
    "fault resilience",
    "escalation",
    "langgraph",
    "supervisor",
}
SYSTEM_KEYWORDS = {
    "whole-project",
    "whole project",
    "system-level",
    "system risk",
    "go/no-go",
    "go no go",
    "release readiness",
    "release decision",
    "failure propagation",
    "end-to-end",
    "end to end",
    "module handoff",
    "living qa",
    "monitoring",
    "monitoring readiness",
    "executive go/no-go",
    "capstone",
}

SPECIALIST_RULES = (
    (
        "projectlens-rag-evaluator",
        RAG_KEYWORDS,
        "Retrieval, grounding, citation, or corpus terms indicate RAG evaluation work.",
    ),
    (
        "projectlens-chatbot-evaluator",
        CHATBOT_KEYWORDS,
        "Prompt, persona, conversation, or safety terms indicate chatbot evaluation work.",
    ),
    (
        "projectlens-classifier-evaluator",
        CLASSIFIER_KEYWORDS,
        "Labels, thresholds, fairness, or calibration terms indicate classifier evaluation work.",
    ),
    (
        "projectlens-agent-evaluator",
        AGENT_KEYWORDS,
        "Workflow, tools, approvals, or escalation terms indicate agent-workflow evaluation.",
    ),
    (
        "projectlens-system-evaluator",
        SYSTEM_KEYWORDS,
        "Whole-project readiness, failure propagation, living QA, or go/no-go terms indicate system-level review.",
    ),
)

REPO_GUIDES_ROUTE_CONFIG = {
    "change-surface": {
        "agent_id": "repo-guides-change-surface",
        "prompt_ids": ["repo-guides-change-surface-triage"],
        "instruction_ids": [
            "repo-guides-navigation",
            "repo-guides-development",
            "repo-guides-evaluation",
        ],
        "guidance_ids": [
            "copilot-instructions",
            "repo-guides-readme",
            "repo-guides-content-index",
            "docs-readme",
            "github-readme",
        ],
        "rationale": "The request is broad, read-only, or crosses multiple repo-guides surfaces, so the change-surface mapper should lead.",
    },
    "navigation": {
        "agent_id": "repo-guides-navigation-role-guides",
        "prompt_ids": ["repo-guides-cross-reference-audit"],
        "instruction_ids": ["repo-guides-navigation"],
        "guidance_ids": [
            "copilot-instructions",
            "repo-guides-readme",
            "repo-guides-content-index",
            "docs-readme",
        ],
        "rationale": "The request is about repo-guides entry points, role guides, or cross-reference discoverability.",
    },
    "development": {
        "agent_id": "repo-guides-development-docs",
        "prompt_ids": ["repo-guides-doc-sync"],
        "instruction_ids": ["repo-guides-development"],
        "guidance_ids": [
            "copilot-instructions",
            "repo-guides-readme",
            "repo-guides-content-index",
            "github-readme",
        ],
        "rationale": "The request focuses on setup, workflow, repository structure, or implementation-summary documentation.",
    },
    "evaluation-docs": {
        "agent_id": "repo-guides-evaluation-docs",
        "prompt_ids": ["repo-guides-evaluation-provenance", "repo-guides-doc-sync"],
        "instruction_ids": ["repo-guides-evaluation"],
        "guidance_ids": [
            "copilot-instructions",
            "repo-guides-readme",
            "repo-guides-content-index",
            "docs-readme",
        ],
        "rationale": "The request targets evaluation-framework, evidence, quality-gate, or executability documentation.",
    },
    "governance": {
        "agent_id": "repo-guides-governance-metrics",
        "prompt_ids": ["repo-guides-evaluation-provenance", "repo-guides-doc-sync"],
        "instruction_ids": ["repo-guides-evaluation"],
        "guidance_ids": [
            "copilot-instructions",
            "repo-guides-readme",
            "repo-guides-content-index",
            "docs-readme",
        ],
        "rationale": "The request focuses on status summaries, thresholds, governance framing, or release-readiness documentation.",
    },
}


def _contains_any(text: str, keywords: set[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def _unique(items: list[str]) -> list[str]:
    ordered: list[str] = []
    seen: set[str] = set()
    for item in items:
        if item not in seen:
            ordered.append(item)
            seen.add(item)
    return ordered


def _truncate_block(text: str, limit: int = 1600) -> str:
    normalized = text.strip()
    if len(normalized) <= limit:
        return normalized
    return f"{normalized[:limit].rstrip()}\n...\n[truncated]"


def _entry_excerpt(kind: SurfaceKind, entry_id: str, registry: KnowledgeBaseRegistry) -> str | None:
    entry = registry.get(kind, entry_id)
    if entry is None:
        return None

    parts: list[str] = []
    if entry.interface and entry.interface.default_prompt:
        parts.append(entry.interface.default_prompt.strip())
    if entry.body:
        parts.append(entry.body.strip())

    combined = "\n\n".join(part for part in parts if part).strip()
    if not combined:
        return None
    return f"[{entry.title}]\n{_truncate_block(combined)}"


def _append_specialist(decision: RoutingDecision, agent_id: str, rationale: str) -> None:
    decision.selected_agent_ids.append(agent_id)
    decision.selected_skill_ids.append(agent_id)
    decision.rationale.append(rationale)


def _match_specialists(normalized_task: str) -> list[tuple[str, str]]:
    matches: list[tuple[str, str]] = []
    for agent_id, keywords, rationale in SPECIALIST_RULES:
        if _contains_any(normalized_task, keywords):
            matches.append((agent_id, rationale))
    return matches


def _preferred_evaluation_agent(specialist_ids: list[str]) -> str:
    if len(specialist_ids) == 1:
        return specialist_ids[0]
    return "projectlens-eval-core"


def _preferred_repo_guides_agent(specialist_focuses: list[str]) -> str:
    for focus in ("governance", "evaluation-docs", "development", "navigation"):
        if focus in specialist_focuses:
            return REPO_GUIDES_ROUTE_CONFIG[focus]["agent_id"]
    return "repo-guides-change-surface"


def _repo_guides_focuses(normalized_task: str) -> list[str]:
    focuses: list[str] = []
    if _contains_any(normalized_task, CHANGE_SURFACE_KEYWORDS):
        focuses.append("change-surface")
    if _contains_any(normalized_task, NAVIGATION_KEYWORDS):
        focuses.append("navigation")
    if _contains_any(normalized_task, DEVELOPMENT_KEYWORDS):
        focuses.append("development")
    if _contains_any(normalized_task, EVALUATION_DOC_KEYWORDS):
        focuses.append("evaluation-docs")
    if _contains_any(normalized_task, GOVERNANCE_DOC_KEYWORDS):
        focuses.append("governance")
    if "development" in focuses and "navigation" in focuses and _contains_any(normalized_task, DEVELOPMENT_KEYWORDS):
        focuses = [focus for focus in focuses if focus != "navigation"]
    return _unique(focuses)


def _extend_repo_guides_decision(decision: RoutingDecision, focus: str) -> None:
    config = REPO_GUIDES_ROUTE_CONFIG[focus]
    decision.selected_agent_ids.append(config["agent_id"])
    decision.selected_prompt_ids.extend(config["prompt_ids"])
    decision.selected_instruction_ids.extend(config["instruction_ids"])
    decision.selected_guidance_ids.extend(config["guidance_ids"])
    decision.rationale.append(config["rationale"])


def route_task(task: str, registry: KnowledgeBaseRegistry) -> RoutingDecision:
    normalized_task = task.lower()
    decision = RoutingDecision(
        task=task,
        family=RouteFamily.UNKNOWN,
        selected_guidance_ids=["copilot-instructions", "repo-guides-readme", "repo-guides-content-index"],
    )

    if _contains_any(normalized_task, DOC_KEYWORDS | CHANGE_SURFACE_KEYWORDS):
        decision.family = RouteFamily.REPO_GUIDES
        decision.rationale.append("The request is documentation-oriented, so it should route through repo-guides maintenance surfaces.")
        focuses = _repo_guides_focuses(normalized_task)
        specialist_focuses = [focus for focus in focuses if focus != "change-surface"]
        use_change_surface = "change-surface" in focuses or len(specialist_focuses) != 1

        if use_change_surface:
            _extend_repo_guides_decision(decision, "change-surface")

        for focus in specialist_focuses:
            _extend_repo_guides_decision(decision, focus)

        if not decision.selected_agent_ids:
            _extend_repo_guides_decision(decision, "change-surface")

        decision.preferred_agent_id = (
            "repo-guides-change-surface"
            if use_change_surface
            else _preferred_repo_guides_agent(specialist_focuses)
        )

    elif _contains_any(normalized_task, EVALUATION_KEYWORDS | RAG_KEYWORDS | CHATBOT_KEYWORDS | CLASSIFIER_KEYWORDS | AGENT_KEYWORDS | SYSTEM_KEYWORDS):
        decision.family = RouteFamily.EVALUATION
        decision.selected_agent_ids.append("projectlens-eval-core")
        decision.selected_skill_ids.append("projectlens-eval-core")
        decision.rationale.append("The request targets evaluation, evidence, rerun scope, or release framing.")
        specialist_matches = _match_specialists(normalized_task)
        specialist_ids = [agent_id for agent_id, _ in specialist_matches]

        for agent_id, rationale in specialist_matches:
            _append_specialist(decision, agent_id, rationale)

        if "projectlens-system-evaluator" in specialist_ids:
            decision.family = RouteFamily.GOVERNANCE

        if specialist_ids:
            decision.preferred_agent_id = _preferred_evaluation_agent(specialist_ids)
            if len(specialist_ids) > 1:
                decision.rationale.append(
                    "The request spans multiple evaluation surfaces, so eval-core should coordinate the specialist follow-up."
                )
        else:
            decision.preferred_agent_id = "projectlens-eval-core"
            decision.rationale.append(
                "No narrower evaluation surface was triggered, so eval-core remains the safest entry point."
            )

    else:
        decision.family = RouteFamily.REPO_GUIDES
        decision.selected_agent_ids.append("repo-guides-change-surface")
        decision.selected_prompt_ids.append("repo-guides-change-surface-triage")
        decision.selected_instruction_ids.append("repo-guides-navigation")
        decision.preferred_agent_id = "repo-guides-change-surface"
        decision.rationale.append("The request does not clearly map to a narrower evaluator or documentation specialist, so the change-surface planner is the safest default.")

    decision.provenance_labels = provenance_for_agent_ids(decision.selected_agent_ids, task)
    decision.warnings.extend(boundary_warnings_for_agent_ids(decision.selected_agent_ids, task))
    decision.warnings.append(corpus_boundary_warning())

    if registry.get(SurfaceKind.GUIDANCE, "copilot-instructions") is None:
        decision.warnings.append("Global Copilot instructions were not found in the runtime registry.")

    decision.selected_agent_ids = _unique(decision.selected_agent_ids)
    decision.selected_prompt_ids = _unique(decision.selected_prompt_ids)
    decision.selected_instruction_ids = _unique(decision.selected_instruction_ids)
    decision.selected_skill_ids = _unique(decision.selected_skill_ids)
    decision.selected_guidance_ids = _unique(decision.selected_guidance_ids)
    decision.warnings = _unique(decision.warnings)
    decision.rationale = _unique(decision.rationale)

    return decision


def compose_task_brief(decision: RoutingDecision, registry: KnowledgeBaseRegistry) -> str:
    guidance_chunks: list[str] = []
    for guidance_id in decision.selected_guidance_ids:
        entry = registry.get(SurfaceKind.GUIDANCE, guidance_id)
        if entry and entry.body:
            guidance_chunks.append(f"[{entry.title}]\n{_truncate_block(entry.body)}")

    instruction_chunks: list[str] = []
    for instruction_id in decision.selected_instruction_ids:
        entry = registry.get(SurfaceKind.INSTRUCTION, instruction_id)
        if entry and entry.body:
            instruction_chunks.append(f"[{entry.title}]\n{_truncate_block(entry.body)}")

    prompt_chunks: list[str] = []
    for prompt_id in decision.selected_prompt_ids:
        entry = registry.get(SurfaceKind.PROMPT, prompt_id)
        if entry and entry.body:
            prompt_chunks.append(f"[{entry.title}]\n{_truncate_block(entry.body)}")

    skill_chunks: list[str] = []
    for skill_id in decision.selected_skill_ids:
        excerpt = _entry_excerpt(SurfaceKind.SKILL, skill_id, registry)
        if excerpt:
            skill_chunks.append(excerpt)

    warning_lines = "\n".join(f"- {warning}" for warning in decision.warnings)
    rationale_lines = "\n".join(f"- {reason}" for reason in decision.rationale)
    provenance_lines = ", ".join(label.value for label in decision.provenance_labels) or "none"

    sections = [
        "You are operating against the ProjectLens .github knowledge base.",
        f"Route family: {decision.family.value}",
        f"Preferred agent: {decision.preferred_agent_id or 'none'}",
        f"Selected agents: {', '.join(decision.selected_agent_ids) or 'none'}",
        f"Selected prompts: {', '.join(decision.selected_prompt_ids) or 'none'}",
        f"Selected instructions: {', '.join(decision.selected_instruction_ids) or 'none'}",
        f"Selected guidance: {', '.join(decision.selected_guidance_ids) or 'none'}",
        f"Provenance labels: {provenance_lines}",
        "Routing rationale:",
        rationale_lines or "- No explicit rationale recorded.",
        "Warnings:",
        warning_lines,
    ]

    if guidance_chunks:
        sections.extend(["Guidance surfaces:", "\n\n".join(guidance_chunks)])
    if instruction_chunks:
        sections.extend(["Scoped instructions:", "\n\n".join(instruction_chunks)])
    if prompt_chunks:
        sections.extend(["Prompt helpers:", "\n\n".join(prompt_chunks)])
    if skill_chunks:
        sections.extend(["Selected skill surfaces:", "\n\n".join(skill_chunks)])

    sections.extend(["User task:", decision.task])
    return "\n\n".join(section for section in sections if section.strip())
