from langgraph.constants import START, END
from langgraph.graph import StateGraph
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage
from langchain.prompts import PromptTemplate

from scripts.langgraph.travel_claims_agent.nodes import extract_fnol_fields_agent, \
    ask_missing_fnol_fields_agent, ask_user, verify_policy_node, fraud_classifier_node, create_claim_node, \
    summarize_fnol_agent, escalate_to_human, analyze_cancel_intent_agent, analyze_clarification_agent, \
    collect_status_fields_agent, ask_missing_status_fields_agent, verify_claim_node, verify_user_identity_node, \
    summarize_status_agent, provide_clarification_agent, wrap_claims_tool
from scripts.langgraph.travel_claims_agent.routers import fnol_router1, clarify_router, cancel_router, fnol_router2, \
    fraud_router, status_router1, status_router2, status_router3, retry_router
from scripts.langgraph.travel_claims_agent.states import RouterState, FNOLSubgraphState, StatusSubgraphState
from scripts.langgraph.travel_claims_agent.helpers import _require_strict_llm
from utils.logging_setup import get_loggers
from config.config import LoggerConfig


def _get_module_loggers():
    return get_loggers(LoggerConfig())

# Accept retrieval dependencies from the caller (UI layer) instead of relying
# on global/session state. This keeps the graph backend-agnostic.
def build_claims_graph(retrieval_deps):
    """
    Build and return the travel claims LangGraph workflow.

    Creates the FNOL and Status subgraphs, wires them into a router graph,
    and injects retrieval dependencies into the nodes that require retrieval.

    Args:
        retrieval_deps: Retrieval dependencies used by claim nodes that call
            the retrieval pipeline.

    Returns:
        A compiled claims graph wrapped with logging, ready to be invoked.
    """
    info_logger, error_logger = _get_module_loggers()

    fnol_builder = StateGraph(FNOLSubgraphState)

    fnol_builder.add_node("extract_fnol_fields_agent", extract_fnol_fields_agent)
    fnol_builder.add_node("ask_missing_fnol_fields_agent", ask_missing_fnol_fields_agent)
    fnol_builder.add_node("ask_user", ask_user)
    fnol_builder.add_node("verify_policy_node", verify_policy_node)
    fnol_builder.add_node("fraud_classifier_node", fraud_classifier_node)
    # Inject retrieval dependencies into nodes via closures (lambda),
    # so nodes remain pure and do not depend on external state.
    fnol_builder.add_node("create_claim_node", lambda s: create_claim_node(s, retrieval_deps))
    fnol_builder.add_node("summarize_fnol_agent", summarize_fnol_agent)
    fnol_builder.add_node("escalate_to_human", escalate_to_human)
    fnol_builder.add_node("analyze_cancel_intent_agent", analyze_cancel_intent_agent)
    fnol_builder.add_node("analyze_clarification_agent", analyze_clarification_agent)
    fnol_builder.add_node("provide_clarification_agent", lambda s: provide_clarification_agent(s, retrieval_deps))

    fnol_builder.add_edge(START, "extract_fnol_fields_agent")
    fnol_builder.add_edge("extract_fnol_fields_agent", "ask_missing_fnol_fields_agent")
    fnol_builder.add_conditional_edges(
        "ask_missing_fnol_fields_agent",
        fnol_router1,
        {"verify_policy_node": "verify_policy_node", "ask_user": "ask_user"},
    )
    fnol_builder.add_conditional_edges(
        "ask_user",
        retry_router,
        {"ask_user": "ask_user", "continue": "analyze_clarification_agent"},
    )
    fnol_builder.add_conditional_edges(
        "analyze_clarification_agent",
        clarify_router,
        {"provide_clarification_agent": "provide_clarification_agent", "continue": "analyze_cancel_intent_agent"}
    )
    fnol_builder.add_edge("provide_clarification_agent", "ask_user")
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
        {
            "escalate_to_human": "escalate_to_human",
            "create_claim_node": "create_claim_node",
            "ask_user": "ask_user",
        }
    )
    fnol_builder.add_edge("create_claim_node", "summarize_fnol_agent")
    fnol_builder.add_edge("summarize_fnol_agent", END)
    fnol_builder.add_edge("escalate_to_human", END)

    fnol_graph = fnol_builder.compile(checkpointer=MemorySaver())

    status_builder = StateGraph(StatusSubgraphState)

    status_builder.add_node("collect_status_fields_agent", collect_status_fields_agent)
    status_builder.add_node("ask_missing_status_fields_agent", ask_missing_status_fields_agent)
    status_builder.add_node("ask_user", ask_user)
    status_builder.add_node("verify_claim_node", verify_claim_node)
    status_builder.add_node("verify_user_identity_node", verify_user_identity_node)
    status_builder.add_node("fraud_classifier_node", fraud_classifier_node)
    status_builder.add_node("summarize_status_agent", lambda s: summarize_status_agent(s, retrieval_deps))
    status_builder.add_node("summarize_fnol_agent", summarize_fnol_agent)
    status_builder.add_node("escalate_to_human", escalate_to_human)
    status_builder.add_node("analyze_cancel_intent_agent", analyze_cancel_intent_agent)
    status_builder.add_node("analyze_clarification_agent", analyze_clarification_agent)
    status_builder.add_node("provide_clarification_agent", lambda s: provide_clarification_agent(s, retrieval_deps))

    status_builder.add_edge(START, "collect_status_fields_agent")
    status_builder.add_edge("collect_status_fields_agent", "ask_missing_status_fields_agent")
    status_builder.add_conditional_edges(
        "ask_missing_status_fields_agent",
        status_router1,
        {"verify_claim_node": "verify_claim_node", "ask_user": "ask_user"},
    )
    status_builder.add_conditional_edges(
        "ask_user",
        retry_router,
        {"ask_user": "ask_user", "continue": "analyze_clarification_agent"},
    )
    status_builder.add_conditional_edges(
        "analyze_clarification_agent",
        clarify_router,
        {"provide_clarification_agent": "provide_clarification_agent", "continue": "analyze_cancel_intent_agent"}
    )
    status_builder.add_edge("provide_clarification_agent", "ask_user")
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
        {
            "escalate_to_human": "escalate_to_human",
            "summarize_status_agent": "summarize_status_agent",
            "ask_user": "ask_user",  # low-confidence fallback
        }
    )
    status_builder.add_edge("summarize_status_agent", END)
    status_builder.add_edge("escalate_to_human", END)

    status_graph = status_builder.compile(checkpointer=MemorySaver())

    def route_intent_agent(state: RouterState):
        """
        Route the user request to the FNOL or Status subgraph and return the resulting state.

        Uses the LLM to classify the latest user message as either a new claim
        request (FNOL) or a claim status request (STATUS), then invokes the
        corresponding subgraph.

        Args:
            state (RouterState): The current router state containing messages,
                persona, and optional context chunks.

        Returns:
            dict: A state update containing the messages, persona, and context_chunks
                returned by the selected subgraph.
        """
        last_human = None
        for msg in reversed(state.get("messages")):
            if isinstance(msg, HumanMessage):
                last_human = msg
                break

        user = last_human.content.strip() if last_human else ""

        prompt = PromptTemplate.from_template("""
        You are ProjectLens, an insurance assistant.
        The user may want to:
        1. file or report a new insurance claim (FNOL flow)
        2. check or verify an existing claim's status (STATUS flow)

        User message:
        "{user_text}"

        Respond with ONE WORD ONLY:
        - "FNOL" if they want to file or report a claim
        - "STATUS" if they want to check an existing claim
        """)

        chain = prompt | _require_strict_llm()
        response = chain.invoke({"user_text": user})
        intent = response.content.strip().upper()

        if intent == "FNOL":
            info_logger.info("Routing to FNOL subgraph.")
            new_state = FNOLSubgraphState(
                messages=state.get("messages"),
                persona=state.get("persona") or ["policyholder"],
                context_chunks=state.get("context_chunks", []),
            )
            result = fnol_graph.invoke(new_state)
            return {
                "messages": result.get("messages", []),
                "persona": result.get("persona", []),
                "context_chunks": result.get("context_chunks", []),
            }
        else:
            info_logger.info("Routing to STATUS subgraph.")
            new_state = StatusSubgraphState(
                messages=state.get("messages"),
                persona=state.get("persona") or ["policyholder"],
                context_chunks=state.get("context_chunks", []),
            )
            result = status_graph.invoke(new_state)
            return {
                "messages": result.get("messages", []),
                "persona": result.get("persona", []),
                "context_chunks": result.get("context_chunks", []),
            }

    main_builder = StateGraph(RouterState)
    main_builder.add_node("route_intent_agent", route_intent_agent)
    main_builder.add_edge(START, "route_intent_agent")

    claims_graph = main_builder.compile(checkpointer=MemorySaver())
    claims_graph = wrap_claims_tool(claims_graph, "travel_claims_graph", tag="agent-tool")

    return claims_graph
