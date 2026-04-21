"""Compatibility facade for the modularized main LangGraph agent.

The implementation has been split into `scripts/langgraph/main_agent_core/`.
Public API remains unchanged: `get_agent_graph(...)`.
"""

from scripts.langgraph.main_agent_core.builder import get_agent_graph

__all__ = ["get_agent_graph"]
