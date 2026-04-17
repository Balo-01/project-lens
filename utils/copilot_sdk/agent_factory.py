from __future__ import annotations

from .models import CustomAgentBlueprint, RegistryEntry, SurfaceKind
from .registry import KnowledgeBaseRegistry

READ_ONLY_TOOLS = ["grep", "glob", "view"]
EVAL_CORE_TOOLS = READ_ONLY_TOOLS + [
    "run_usage_unit_tests",
    "draft_issue_report",
]
RAG_TOOLS = READ_ONLY_TOOLS + [
    "run_usage_unit_tests",
    "run_document_ingestion",
    "run_rag_evaluation",
    "draft_issue_report",
]
MANUAL_EVALUATOR_TOOLS = READ_ONLY_TOOLS + ["draft_issue_report"]
SYSTEM_EVALUATOR_TOOLS = READ_ONLY_TOOLS + ["run_usage_unit_tests", "draft_issue_report"]

SKILL_TOOL_MAP = {
    "projectlens-eval-core": EVAL_CORE_TOOLS,
    "projectlens-rag-evaluator": RAG_TOOLS,
    "projectlens-chatbot-evaluator": MANUAL_EVALUATOR_TOOLS,
    "projectlens-classifier-evaluator": MANUAL_EVALUATOR_TOOLS,
    "projectlens-agent-evaluator": MANUAL_EVALUATOR_TOOLS,
    "projectlens-system-evaluator": SYSTEM_EVALUATOR_TOOLS,
}

TOOL_ALIASES = {
    "read": ["view"],
    "view": ["view"],
    "search": ["grep", "glob"],
    "grep": ["grep"],
    "glob": ["glob"],
    "edit": ["edit"],
    "write": ["edit"],
    "execute": ["bash"],
    "bash": ["bash"],
    "shell": ["bash"],
    "todo": ["todo"],
    "web": ["web"],
}


def normalize_tools(tools: list[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()

    for tool in tools:
        candidates = TOOL_ALIASES.get(tool.lower(), [tool])
        for candidate in candidates:
            if candidate not in seen:
                normalized.append(candidate)
                seen.add(candidate)
    return normalized


def _skill_prompt(entry: RegistryEntry) -> str:
    prompt_parts: list[str] = []
    if entry.interface and entry.interface.default_prompt:
        prompt_parts.append(entry.interface.default_prompt.strip())
    if entry.body:
        prompt_parts.append(entry.body.strip())
    return "\n\n".join(part for part in prompt_parts if part).strip()


def _build_agent_blueprint(entry: RegistryEntry) -> CustomAgentBlueprint:
    display_name = entry.interface.display_name if entry.interface and entry.interface.display_name else entry.title
    description = (
        entry.interface.short_description
        if entry.interface and entry.interface.short_description
        else entry.description or entry.title
    )

    if entry.kind == SurfaceKind.AGENT:
        tools = normalize_tools(entry.tools)
        prompt = entry.body.strip()
    else:
        tools = SKILL_TOOL_MAP.get(entry.id, READ_ONLY_TOOLS)
        prompt = _skill_prompt(entry)

    return CustomAgentBlueprint(
        name=entry.slug,
        display_name=display_name,
        description=description,
        tools=tools or None,
        prompt=prompt,
    )


def build_custom_agent_blueprints(registry: KnowledgeBaseRegistry) -> list[CustomAgentBlueprint]:
    blueprints: list[CustomAgentBlueprint] = []

    for kind in (SurfaceKind.AGENT, SurfaceKind.SKILL):
        for entry in registry.list_by_kind(kind):
            blueprints.append(_build_agent_blueprint(entry))

    return blueprints
