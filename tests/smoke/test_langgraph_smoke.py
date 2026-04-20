import ast
import os
import unittest


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _function_names(path: str):
    module = ast.parse(_read(path), filename=path)
    return {n.name for n in module.body if isinstance(n, ast.FunctionDef)}


class TestLangGraphModuleSmoke(unittest.TestCase):
    def test_main_agent_facade_wiring(self):
        path = os.path.join(ROOT, "scripts", "langgraph", "main_agent.py")
        text = _read(path)
        self.assertIn("from scripts.langgraph.main_agent_core.builder import get_agent_graph", text)
        self.assertIn('__all__ = ["get_agent_graph"]', text)

    def test_main_agent_core_builder_shape(self):
        path = os.path.join(ROOT, "scripts", "langgraph", "main_agent_core", "builder.py")
        funcs = _function_names(path)
        self.assertIn("get_agent_graph", funcs)
        self.assertIn("StateGraph", _read(path))

    def test_travel_policy_facade_and_builder_shape(self):
        facade = os.path.join(ROOT, "scripts", "langgraph", "travel_policy_agent", "travel_policy_graph.py")
        core = os.path.join(ROOT, "scripts", "langgraph", "travel_policy_agent", "core", "builder.py")
        self.assertIn("from scripts.langgraph.travel_policy_agent.core.builder import build_travel_graph", _read(facade))
        self.assertIn("build_travel_graph", _function_names(core))

    def test_travel_claims_nodes_facade_exports(self):
        path = os.path.join(ROOT, "scripts", "langgraph", "travel_claims_agent", "nodes.py")
        text = _read(path)
        required = [
            "extract_fnol_fields_agent",
            "ask_missing_fnol_fields_agent",
            "fraud_classifier_node",
            "create_claim_node",
            "collect_status_fields_agent",
            "provide_clarification_agent",
            "wrap_claims_tool",
        ]
        for name in required:
            self.assertIn(name, text)

    def test_travel_policy_utils_facade_exports(self):
        path = os.path.join(ROOT, "scripts", "langgraph", "travel_policy_agent", "utils.py")
        text = _read(path)
        required = [
            "get_last_message",
            "build_reply_prompt",
            "build_extraction_prompt",
            "_generate_demo_policy_pdf",
            "save_policy_snapshot",
        ]
        for name in required:
            self.assertIn(name, text)

    def test_refactor_module_presence(self):
        expected_files = [
            os.path.join(ROOT, "scripts", "langgraph", "main_agent_core", "state.py"),
            os.path.join(ROOT, "scripts", "langgraph", "main_agent_core", "prompts.py"),
            os.path.join(ROOT, "scripts", "langgraph", "main_agent_core", "nodes.py"),
            os.path.join(ROOT, "scripts", "langgraph", "travel_policy_agent", "core", "schemas.py"),
            os.path.join(ROOT, "scripts", "langgraph", "travel_claims_agent", "nodes_core", "fnol.py"),
            os.path.join(ROOT, "scripts", "langgraph", "travel_claims_agent", "nodes_core", "status.py"),
            os.path.join(ROOT, "scripts", "langgraph", "travel_claims_agent", "nodes_core", "fraud.py"),
            os.path.join(ROOT, "scripts", "langgraph", "travel_policy_agent", "utils_core", "prompts.py"),
            os.path.join(ROOT, "scripts", "langgraph", "travel_policy_agent", "utils_core", "pdf_tools.py"),
        ]
        for f in expected_files:
            self.assertTrue(os.path.exists(f), f"Missing expected module: {f}")


if __name__ == "__main__":
    unittest.main()
