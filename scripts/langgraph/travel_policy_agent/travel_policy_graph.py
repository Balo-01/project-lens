"""Compatibility facade for the modularized travel policy graph.

Implementation lives in `scripts/langgraph/travel_policy_agent/core/`.
Public API remains `build_travel_graph()`.
"""

from scripts.langgraph.travel_policy_agent.core.builder import build_travel_graph

__all__ = ["build_travel_graph"]
