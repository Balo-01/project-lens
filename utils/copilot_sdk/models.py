from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SurfaceKind(str, Enum):
    GUIDANCE = "guidance"
    AGENT = "agent"
    PROMPT = "prompt"
    INSTRUCTION = "instruction"
    SKILL = "skill"


class RouteFamily(str, Enum):
    REPO_GUIDES = "repo-guides"
    EVALUATION = "evaluation"
    GOVERNANCE = "governance"
    UNKNOWN = "unknown"


class ProvenanceLabel(str, Enum):
    REPO_MEASURED = "repo-measured"
    MANUAL_SOURCE_MATERIAL = "manual/source-material"
    PARTIAL = "partial"
    ROADMAP = "roadmap"


class SurfaceSection(BaseModel):
    heading: str
    content: str


class InterfaceMetadata(BaseModel):
    display_name: str | None = None
    short_description: str | None = None
    default_prompt: str | None = None


class RegistryEntry(BaseModel):
    kind: SurfaceKind
    id: str
    slug: str
    title: str
    description: str = ""
    source_path: str
    frontmatter: dict[str, Any] = Field(default_factory=dict)
    body: str = ""
    tools: list[str] = Field(default_factory=list)
    argument_hint: str | None = None
    agent_ref: str | None = None
    apply_to: list[str] = Field(default_factory=list)
    sections: list[SurfaceSection] = Field(default_factory=list)
    references: list[str] = Field(default_factory=list)
    interface: InterfaceMetadata | None = None


class RoutingDecision(BaseModel):
    task: str
    family: RouteFamily
    preferred_agent_id: str | None = None
    selected_agent_ids: list[str] = Field(default_factory=list)
    selected_prompt_ids: list[str] = Field(default_factory=list)
    selected_instruction_ids: list[str] = Field(default_factory=list)
    selected_skill_ids: list[str] = Field(default_factory=list)
    selected_guidance_ids: list[str] = Field(default_factory=list)
    provenance_labels: list[ProvenanceLabel] = Field(default_factory=list)
    rationale: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class CustomAgentBlueprint(BaseModel):
    name: str
    display_name: str
    description: str
    tools: list[str] | None = None
    prompt: str
    infer: bool = True


class CommandExecutionResult(BaseModel):
    description: str | None = None
    surface_module: str | None = None
    surface_path: str | None = None
    command: list[str]
    exit_code: int
    stdout: str
    stderr: str
    artifact_paths: list[str] = Field(default_factory=list)


class IssueDraft(BaseModel):
    template_id: str
    title: str
    body: str


class GovernanceEvidence(BaseModel):
    label: ProvenanceLabel
    summary: str
    source_paths: list[str] = Field(default_factory=list)


class GovernanceSummary(BaseModel):
    task: str
    route_family: RouteFamily
    preferred_agent_id: str | None = None
    provenance_labels: list[ProvenanceLabel] = Field(default_factory=list)
    release_readiness: str
    posture_summary: str
    evidence: list[GovernanceEvidence] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    escalation_recommended: bool = False
    escalation_reason: str | None = None
    escalation_draft: IssueDraft | None = None
