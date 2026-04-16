from __future__ import annotations

from pathlib import Path
from unittest import TestCase

from utils.copilot_sdk.models import SurfaceKind
from utils.copilot_sdk.registry import build_registry


class TestCopilotSdkRegistry(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = Path(__file__).resolve().parents[3]

    def test_registry_loads_expected_surface_kinds(self) -> None:
        registry = build_registry(self.repo_root)

        self.assertIsNotNone(registry.get(SurfaceKind.GUIDANCE, "copilot-instructions"))
        self.assertIsNotNone(registry.get(SurfaceKind.AGENT, "repo-guides-change-surface"))
        self.assertIsNotNone(registry.get(SurfaceKind.PROMPT, "repo-guides-doc-sync"))
        self.assertIsNotNone(registry.get(SurfaceKind.INSTRUCTION, "repo-guides-navigation"))
        self.assertIsNotNone(registry.get(SurfaceKind.SKILL, "projectlens-eval-core"))

    def test_skill_interface_metadata_is_attached(self) -> None:
        registry = build_registry(self.repo_root)
        entry = registry.get(SurfaceKind.SKILL, "projectlens-eval-core")

        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertIsNotNone(entry.interface)
        assert entry.interface is not None
        self.assertEqual(entry.interface.display_name, "ProjectLens Eval Core")
        self.assertIn("scope this ProjectLens evaluation task", entry.interface.default_prompt)
