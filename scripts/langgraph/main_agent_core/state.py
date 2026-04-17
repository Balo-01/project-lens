from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, TypedDict

Direction = Literal["claim", "policy", "policy_create", "insurance", "basic", "clarify"]


class AgentState(TypedDict, total=False):
    user_input: str
    persona: Optional[str]
    base_system_prompt: Optional[str]
    history: List[Dict[str, str]]
    blocked: bool
    sanitized_question: str
    supervisor_answer: Optional[str]
    supervisor_direction: Optional[Direction]
    context_chunks: List[Dict[str, Any]]
    clarifier_prompt: Optional[str]
    clarification_value: Optional[str]
    prompt_to_answer: str
    answer: str
    show_references: bool
    rag_found: bool
    use_open_domain: bool
    awaiting_policy_create: bool
    thread_id: Optional[str]
    policy_snapshot: Dict[str, Any]
    policy_pdf_path: Optional[str]
    awaiting_claim: bool
    claim_snapshot: Dict[str, Any]
    claim_pdf_path: Optional[str]
