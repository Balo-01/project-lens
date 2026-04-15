from typing import Union

from scripts.langgraph.travel_claims_agent.states import FNOLSubgraphState, StatusSubgraphState


def fnol_router1(state: FNOLSubgraphState) -> str:
    if state.get("submission_ready"):
        return "verify_policy_node"
    return "ask_user"

def fnol_router2(state: FNOLSubgraphState) -> str:
    if not state.get("policy_valid"):
        return "ask_user"
    return "fraud_classifier_node"

def status_router1(state: StatusSubgraphState) -> str:
    if state.get("submission_ready"):
        return "verify_claim_node"
    return "ask_user"

def status_router2(state: StatusSubgraphState) -> str:
    if not state.get("claim_verified"):
        return "ask_user"
    return "verify_user_identity_node"

def status_router3(state: StatusSubgraphState) -> str:
    if not state.get("user_verified"):
        return "ask_user"
    return "fraud_classifier_node"

def fraud_router(state: Union[FNOLSubgraphState, StatusSubgraphState]) -> str:
    """Router after fraud check — robust version."""
    validity = state.get("interaction_validity", "").lower()

    if validity in ["fraudulent", "false"]:
        return "escalate_to_human"
    elif hasattr(state, "fnol_data"):
        return "create_claim_node"
    else:
        return "summarize_status_agent"

def cancel_router(state: FNOLSubgraphState) -> str:
    """Router that decides whether to restart or continue."""
    if state.get("cancel_requested"):
        return "restart"
    return "continue"

def clarify_router(state: Union[FNOLSubgraphState, StatusSubgraphState]) -> str:
    """Route based on whether clarification was needed."""
    if state.get("clarification_needed"):
        return "provide_clarification_agent"
    return "continue"

def retry_router(state: Union[FNOLSubgraphState, StatusSubgraphState]) -> str:
    """Route back to ask_user if a retry was requested due to blocked input."""
    if state.get("retry"):
        return "ask_user"
    return "continue"
