from __future__ import annotations

from pathlib import Path
from unittest import TestCase

from utils.copilot_sdk.models import SurfaceKind
from utils.copilot_sdk.parsers import build_registry_entry, parse_frontmatter


class TestCopilotSdkParsers(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = Path(__file__).resolve().parents[3]

    def test_agent_frontmatter_is_parsed(self) -> None:
        path = self.repo_root / ".github/agents/repo-guides-change-surface.agent.md"
        frontmatter, body = parse_frontmatter(path.read_text(encoding="utf-8"))

        self.assertEqual(frontmatter["name"], "Repo Guides Change Surface Map")
        self.assertIn("read-only repo-guides planning specialist", body)
        self.assertEqual(frontmatter["tools"], ["read", "search", "todo"])

    def test_instruction_apply_to_is_normalized(self) -> None:
        path = self.repo_root / ".github/instructions/repo-guides-evaluation.instructions.md"
        entry = build_registry_entry(
            kind=SurfaceKind.INSTRUCTION,
            path=path,
            repo_root=self.repo_root,
            slug="repo-guides-evaluation",
            entry_id="repo-guides-evaluation",
        )

        self.assertGreaterEqual(len(entry.apply_to), 2)
        self.assertIn(".github/repo-guides/evaluation-framework.md", entry.apply_to[0])
