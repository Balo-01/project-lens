from langgraph.constants import START, END
from langgraph.graph import StateGraph
from langgraph.checkpoint.memory import MemorySaver

from scripts.langgraph.travel_claims_agent.nodes import route_intent_agent, extract_fnol_fields_agent, \
    ask_missing_fnol_fields_agent, ask_user, verify_policy_node, fraud_classifier_node, create_claim_node, \
    summarize_fnol_agent, escalate_to_human, analyze_cancel_intent_agent, analyze_clarification_agent, \
    collect_status_fields_agent, ask_missing_status_fields_agent, verify_claim_node, verify_user_identity_node, \
    summarize_status_agent
from scripts.langgraph.travel_claims_agent.routers import fnol_router1, clarify_router, cancel_router, fnol_router2, \
    fraud_router, status_router1, status_router2, status_router3
from scripts.langgraph.travel_claims_agent.states import RouterState, FNOLSubgraphState, StatusSubgraphState

memory = MemorySaver()


main_builder = StateGraph(RouterState)

main_builder.add_node("route_intent_agent", route_intent_agent)

main_builder.add_edge(START, "route_intent_agent")

claims_graph = main_builder.compile(checkpointer=memory)


fnol_builder = StateGraph(FNOLSubgraphState)

fnol_builder.add_node("extract_fnol_fields_agent", extract_fnol_fields_agent)
fnol_builder.add_node("ask_missing_fnol_fields_agent", ask_missing_fnol_fields_agent)
fnol_builder.add_node("ask_user", ask_user)
fnol_builder.add_node("verify_policy_node", verify_policy_node)
fnol_builder.add_node("fraud_classifier_node", fraud_classifier_node)
fnol_builder.add_node("create_claim_node", create_claim_node)
fnol_builder.add_node("summarize_fnol_agent", summarize_fnol_agent)
fnol_builder.add_node("escalate_to_human", escalate_to_human)
fnol_builder.add_node("analyze_cancel_intent_agent", analyze_cancel_intent_agent)
fnol_builder.add_node("analyze_clarification_agent", analyze_clarification_agent)

fnol_builder.add_edge(START, "extract_fnol_fields_agent")
fnol_builder.add_edge("extract_fnol_fields_agent", "ask_missing_fnol_fields_agent")
fnol_builder.add_conditional_edges(
    "ask_missing_fnol_fields_agent",
    fnol_router1,
    {"verify_policy_node": "verify_policy_node", "ask_user": "ask_user"},
)
fnol_builder.add_edge(
    "ask_user",
    "analyze_clarification_agent")
fnol_builder.add_conditional_edges(
    "analyze_clarification_agent",
    clarify_router,
    {"ask_user": "ask_user", "continue": "analyze_cancel_intent_agent"}
)
fnol_builder.add_conditional_edges(
    "analyze_cancel_intent_agent",
    cancel_router,
    {"restart": END, "continue": "extract_fnol_fields_agent"},
)
fnol_builder.add_conditional_edges(
    "verify_policy_node",
    fnol_router2,
    {"fraud_classifier_node": "fraud_classifier_node", "ask_user": "ask_user"},
)
fnol_builder.add_conditional_edges(
    "fraud_classifier_node",
    fraud_router,
    {"escalate_to_human": "escalate_to_human", "create_claim_node": "create_claim_node"},
)
fnol_builder.add_edge("create_claim_node", "summarize_fnol_agent")
fnol_builder.add_edge("summarize_fnol_agent", END)
fnol_builder.add_edge("escalate_to_human", END)

fnol_subgraph = fnol_builder.compile(checkpointer=memory)


status_builder = StateGraph(StatusSubgraphState)

status_builder.add_node("collect_status_fields_agent", collect_status_fields_agent)
status_builder.add_node("ask_missing_status_fields_agent", ask_missing_status_fields_agent)
status_builder.add_node("ask_user", ask_user)
status_builder.add_node("verify_claim_node", verify_claim_node)
status_builder.add_node("verify_user_identity_node", verify_user_identity_node)
status_builder.add_node("fraud_classifier_node", fraud_classifier_node)
status_builder.add_node("summarize_status_agent", summarize_status_agent)
status_builder.add_node("escalate_to_human", escalate_to_human)
status_builder.add_node("analyze_cancel_intent_agent", analyze_cancel_intent_agent)
status_builder.add_node("analyze_clarification_agent", analyze_clarification_agent)

status_builder.add_edge(START, "collect_status_fields_agent")
status_builder.add_edge("collect_status_fields_agent", "ask_missing_status_fields_agent")
status_builder.add_conditional_edges(
    "ask_missing_status_fields_agent",
    status_router1,
    {"verify_claim_node": "verify_claim_node", "ask_user": "ask_user"},
)
status_builder.add_edge("ask_user", "analyze_clarification_agent")
status_builder.add_conditional_edges(
    "analyze_clarification_agent",
    clarify_router,
    {"ask_user": "ask_user", "continue": "analyze_cancel_intent_agent"}
)
status_builder.add_conditional_edges(
    "analyze_cancel_intent_agent",
    cancel_router,
    {"restart": END, "continue": "collect_status_fields_agent"},
)
status_builder.add_conditional_edges(
    "verify_claim_node",
    status_router2,
    {"verify_user_identity_node": "verify_user_identity_node", "ask_user": "ask_user"},
)
status_builder.add_conditional_edges(
    "verify_user_identity_node",
    status_router3,
    {"fraud_classifier_node": "fraud_classifier_node", "ask_user": "ask_user"},
)
status_builder.add_conditional_edges(
    "fraud_classifier_node",
    fraud_router,
    {"escalate_to_human": "escalate_to_human", "summarize_status_agent": "summarize_status_agent"},
)
status_builder.add_edge("summarize_status_agent", END)
status_builder.add_edge("escalate_to_human", END)

status_builder = status_builder.compile(checkpointer=memory)
