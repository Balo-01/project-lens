from __future__ import annotations

from pathlib import Path
from unittest import TestCase

from utils.copilot_sdk.agent_factory import build_custom_agent_blueprints
from utils.copilot_sdk.registry import build_registry


class TestCopilotSdkAgentFactory(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = Path(__file__).resolve().parents[3]
        cls.registry = build_registry(cls.repo_root)

    def test_builds_repo_guides_navigation_agent_with_normalized_tools(self) -> None:
        blueprints = build_custom_agent_blueprints(self.registry)
        blueprint = next(item for item in blueprints if item.name == "repo-guides-navigation-role-guides")

        self.assertEqual(blueprint.display_name, "Repo Guides Navigation & Role Guides")
        self.assertEqual(blueprint.tools, ["view", "grep", "glob", "edit", "bash", "todo"])
        self.assertIn("specialist for repo-guides navigation", blueprint.prompt)

    def test_builds_repo_guides_change_surface_agent_with_read_only_tools(self) -> None:
        blueprints = build_custom_agent_blueprints(self.registry)
        blueprint = next(item for item in blueprints if item.name == "repo-guides-change-surface")

        self.assertEqual(blueprint.tools, ["view", "grep", "glob", "todo"])
        self.assertIn("read-only repo-guides planning specialist", blueprint.prompt)
