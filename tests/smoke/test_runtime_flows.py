import importlib
import importlib.util
import os
import sys
import types
import unittest
from unittest.mock import patch


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


class FakeCommand:
    def __init__(self, resume=None):
        self.resume = resume


class FakeCompiledGraph:
    def __init__(self, nodes, cond_edges):
        self.nodes = nodes
        self.cond_edges = cond_edges

    def invoke(self, state_in, config=None):
        if isinstance(state_in, FakeCommand):
            return {"answer": "resume-ok"}

        state = dict(state_in)
        state.update(self.nodes["prepare"](state) or {})

        nxt = self.cond_edges["prepare"](state)
        if nxt == "guardrails_in":
            state.update(self.nodes["guardrails_in"](state) or {})
            nxt = self.cond_edges["guardrails_in"](state)

        if nxt == "supervisor":
            state.update(self.nodes["supervisor"](state) or {})
            nxt = self.cond_edges["supervisor"](state)

        if nxt == "basic":
            state.update(self.nodes["basic"](state) or {})
            state.update(self.nodes["guardrails_out"](state) or {})
            return state

        if nxt == "policy_create":
            state.update(self.nodes["policy_create"](state) or {})
            return state

        if nxt == "claim":
            state.update(self.nodes["claim"](state) or {})
            state.update(self.nodes["guardrails_out"](state) or {})
            return state

        if nxt == "retrieve":
            state.update(self.nodes["retrieve"](state) or {})
            state.update(self.nodes["maybe_clarify"](state) or {})
            state.update(self.nodes["build_prompt"](state) or {})
            state.update(self.nodes["generate"](state) or {})
            state.update(self.nodes["guardrails_out"](state) or {})
            return state

        return state


class FakeStateGraph:
    def __init__(self, _state_type):
        self.nodes = {}
        self.cond_edges = {}

    def add_node(self, name, fn):
        self.nodes[name] = fn

    def add_edge(self, _src, _dst):
        return None

    def add_conditional_edges(self, src, fn):
        self.cond_edges[src] = fn

    def compile(self, checkpointer=None):
        return FakeCompiledGraph(self.nodes, self.cond_edges)


def _load_schemas_module():
    schemas_path = os.path.join(
        ROOT,
        "scripts",
        "langgraph",
        "travel_policy_agent",
        "core",
        "schemas.py",
    )
    spec = importlib.util.spec_from_file_location("travel_policy_schemas_for_test", schemas_path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class TestSchemaDefaults(unittest.TestCase):
    def test_corrections_payload_has_isolated_items_list(self):
        schemas = _load_schemas_module()

        first = schemas.CorrectionsPayload()
        second = schemas.CorrectionsPayload()

        first.items.append(schemas.Correction(field="destination", new_value="Italy"))

        self.assertEqual(1, len(first.items))
        self.assertEqual(0, len(second.items))


class TestRuntimeFlows(unittest.TestCase):
    def _run_with_direction(self, direction: str):
        nodes_mod = types.ModuleType("scripts.langgraph.main_agent_core.nodes")

        def n_prepare(_state):
            return {"sanitized_question": "hello"}

        def n_guardrails_in(_state, _models, _logger):
            return {"blocked": False}

        def n_supervisor(_state, _models):
            return {"supervisor_direction": direction}

        def n_basic(_state, _models):
            return {"answer": "basic-ok", "show_references": False}

        def n_retrieve(_state, _retrieval_deps=None):
            return {
                "context_chunks": [{"content": "ctx", "cosine_score": 0.91}],
                "rag_found": True,
            }

        def n_maybe_clarify(_state, _models):
            return {}

        def n_build_prompt(_state):
            return {"prompt_to_answer": "prompt"}

        def n_generate(_state, _models):
            return {"answer": "rag-ok", "show_references": True}

        def n_guardrails_out(_state, _logger):
            return {}

        def make_n_policy(_graph):
            return lambda _state: {
                "answer": "policy-create-ok",
                "policy_pdf_path": "out_policies/policy.pdf",
            }

        def make_n_claim(_graph, _logger):
            return lambda _state: {"answer": "claim-ok"}

        nodes_mod.make_n_claim = make_n_claim
        nodes_mod.make_n_policy = make_n_policy
        nodes_mod.n_basic = n_basic
        nodes_mod.n_build_prompt = n_build_prompt
        nodes_mod.n_generate = n_generate
        nodes_mod.n_guardrails_in = n_guardrails_in
        nodes_mod.n_guardrails_out = n_guardrails_out
        nodes_mod.n_maybe_clarify = n_maybe_clarify
        nodes_mod.n_prepare = n_prepare
        nodes_mod.n_retrieve = n_retrieve
        nodes_mod.n_supervisor = n_supervisor

        claims_graphs_mod = types.ModuleType("scripts.langgraph.travel_claims_agent.graphs")
        claims_graphs_mod.build_claims_graph = lambda _deps=None: object()

        policy_graph_mod = types.ModuleType("scripts.langgraph.travel_policy_agent.travel_policy_graph")
        policy_graph_mod.build_travel_graph = lambda: object()

        helpers_mod = types.ModuleType("scripts.langgraph.main_agent_core.helpers")
        helpers_mod.normalize_history = lambda hist: hist or []

        lg_graph_mod = types.ModuleType("langgraph.graph")
        lg_graph_mod.START = "__start__"
        lg_graph_mod.END = "__end__"
        lg_graph_mod.StateGraph = FakeStateGraph

        lg_checkpoint_mod = types.ModuleType("langgraph.checkpoint.memory")
        lg_checkpoint_mod.MemorySaver = lambda: object()

        lg_types_mod = types.ModuleType("langgraph.types")
        lg_types_mod.Command = FakeCommand

        module_overrides = {
            "scripts.langgraph.main_agent_core.nodes": nodes_mod,
            "scripts.langgraph.main_agent_core.helpers": helpers_mod,
            "scripts.langgraph.travel_claims_agent.graphs": claims_graphs_mod,
            "scripts.langgraph.travel_policy_agent.travel_policy_graph": policy_graph_mod,
            "langgraph.graph": lg_graph_mod,
            "langgraph.checkpoint.memory": lg_checkpoint_mod,
            "langgraph.types": lg_types_mod,
        }

        with patch.dict(sys.modules, module_overrides):
            sys.modules.pop("scripts.langgraph.main_agent_core.builder", None)
            builder = importlib.import_module("scripts.langgraph.main_agent_core.builder")
            _graph, run_user_message, _resume = builder.get_agent_graph(models={})
            return run_user_message(
                "hello",
                thread_id="test-thread",
                history=[{"role": "user", "content": "hello"}],
                persona_val="policyholder",
                base_prompt="base",
            )

    def test_basic_flow_executes_and_returns_answer(self):
        result = self._run_with_direction("basic")
        self.assertEqual("basic-ok", result.get("answer"))
        self.assertFalse(bool(result.get("show_references")))

    def test_rag_flow_executes_and_returns_context(self):
        result = self._run_with_direction("policy")
        self.assertEqual("rag-ok", result.get("answer"))
        self.assertTrue(bool(result.get("show_references")))
        self.assertTrue(bool(result.get("context_chunks")))

    def test_agentic_policy_create_flow_executes(self):
        result = self._run_with_direction("policy_create")
        self.assertEqual("policy-create-ok", result.get("answer"))
        self.assertTrue(bool(result.get("policy_pdf_path")))


if __name__ == "__main__":
    unittest.main()
