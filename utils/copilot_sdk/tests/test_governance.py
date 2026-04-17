from __future__ import annotations

import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from unittest import TestCase

from scripts.copilot_sdk.main import _handle_governance
from utils.copilot_sdk.governance import build_governance_summary, render_governance_summary
from utils.copilot_sdk.registry import build_registry
from utils.copilot_sdk.router import route_task


class TestCopilotSdkGovernance(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = Path(__file__).resolve().parents[3]
        cls.registry = build_registry(cls.repo_root)

    def test_system_governance_summary_stays_no_go_and_builds_escalation_draft(self) -> None:
        task = "Assemble a whole-project go/no-go and living QA monitoring review for release readiness."
        decision = route_task(task, self.registry)

        summary = build_governance_summary(task, decision, include_escalation_draft=True)

        self.assertEqual(summary.release_readiness, "no-go")
        self.assertTrue(summary.escalation_recommended)
        self.assertIsNotNone(summary.escalation_draft)
        self.assertIn("NO-GO", summary.posture_summary)
        self.assertTrue(any(entry.label.value == "manual/source-material" for entry in summary.evidence))
        self.assertTrue(any(entry.label.value == "roadmap" for entry in summary.evidence))
        self.assertTrue(any("release board" in blocker for blocker in summary.blockers))
        self.assertIn(".github/repo-guides/release-governance.md", summary.escalation_draft.body)

    def test_rag_governance_summary_marks_manual_review_and_partial_boundary(self) -> None:
        task = "What evaluation evidence should I rerun after an embedding and retrieval change in the RAG stack?"
        decision = route_task(task, self.registry)

        summary = build_governance_summary(task, decision)

        self.assertEqual(summary.release_readiness, "manual-review-required")
        self.assertFalse(any(entry.label.value == "manual/source-material" for entry in summary.evidence))
        self.assertTrue(any(entry.label.value == "repo-measured" for entry in summary.evidence))
        self.assertTrue(any(entry.label.value == "partial" for entry in summary.evidence))
        rendered = render_governance_summary(summary)
        self.assertIn("release_readiness: manual-review-required", rendered)
        self.assertIn("scripts/RAG_eval/rag_eval.py", rendered)

    def test_cli_governance_handler_emits_json_payload(self) -> None:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            exit_code = _handle_governance(
                "Assemble a whole-project go/no-go review for release readiness.",
                True,
                True,
            )

        self.assertEqual(exit_code, 0)
        parsed = json.loads(buffer.getvalue())
        self.assertEqual(parsed["release_readiness"], "no-go")
        self.assertTrue(parsed["escalation_recommended"])
        self.assertEqual(parsed["route_family"], "governance")
