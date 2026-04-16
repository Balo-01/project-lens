from __future__ import annotations

from pathlib import Path
from unittest import TestCase

from utils.copilot_sdk.models import ProvenanceLabel, RouteFamily
from utils.copilot_sdk.registry import build_registry
from utils.copilot_sdk.router import compose_task_brief, route_task


class TestCopilotSdkRouter(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = Path(__file__).resolve().parents[3]
        cls.registry = build_registry(cls.repo_root)

    def test_routes_repo_guides_request_to_navigation_family(self) -> None:
        decision = route_task(
            "Update the repo-guides README and content index so discoverability stays aligned.",
            self.registry,
        )

        self.assertEqual(decision.family, RouteFamily.REPO_GUIDES)
        self.assertEqual(decision.preferred_agent_id, "repo-guides-navigation-role-guides")
        self.assertEqual(decision.selected_agent_ids, ["repo-guides-navigation-role-guides"])
        self.assertIn("repo-guides-cross-reference-audit", decision.selected_prompt_ids)
        self.assertEqual(decision.selected_instruction_ids, ["repo-guides-navigation"])
        self.assertIn("repo-guides-content-index", decision.selected_guidance_ids)
        self.assertIn("docs-readme", decision.selected_guidance_ids)

    def test_routes_repo_guides_request_to_development_docs_family(self) -> None:
        decision = route_task(
            "Update the developer guide and environment configurations docs for the new setup workflow.",
            self.registry,
        )

        self.assertEqual(decision.family, RouteFamily.REPO_GUIDES)
        self.assertEqual(decision.preferred_agent_id, "repo-guides-development-docs")
        self.assertEqual(decision.selected_agent_ids, ["repo-guides-development-docs"])
        self.assertEqual(decision.selected_prompt_ids, ["repo-guides-doc-sync"])
        self.assertEqual(decision.selected_instruction_ids, ["repo-guides-development"])
        self.assertIn("github-readme", decision.selected_guidance_ids)

    def test_routes_repo_guides_request_to_evaluation_docs_family(self) -> None:
        decision = route_task(
            "Refresh the evaluation framework, quality gates, and test-data access docs to keep provenance explicit.",
            self.registry,
        )

        self.assertEqual(decision.family, RouteFamily.REPO_GUIDES)
        self.assertEqual(decision.preferred_agent_id, "repo-guides-evaluation-docs")
        self.assertEqual(decision.selected_agent_ids, ["repo-guides-evaluation-docs"])
        self.assertIn("repo-guides-evaluation-provenance", decision.selected_prompt_ids)
        self.assertIn("repo-guides-doc-sync", decision.selected_prompt_ids)
        self.assertEqual(decision.selected_instruction_ids, ["repo-guides-evaluation"])
        self.assertIn("docs-readme", decision.selected_guidance_ids)

    def test_routes_repo_guides_request_to_governance_family(self) -> None:
        decision = route_task(
            "Update the performance analysis and release governance docs with the latest risk posture wording.",
            self.registry,
        )

        self.assertEqual(decision.family, RouteFamily.REPO_GUIDES)
        self.assertEqual(decision.preferred_agent_id, "repo-guides-governance-metrics")
        self.assertEqual(decision.selected_agent_ids, ["repo-guides-governance-metrics"])
        self.assertIn("repo-guides-evaluation-provenance", decision.selected_prompt_ids)
        self.assertEqual(decision.selected_instruction_ids, ["repo-guides-evaluation"])

    def test_routes_cross_surface_repo_guides_request_to_change_surface_first(self) -> None:
        decision = route_task(
            "Triage which repo-guides README, content index, and quality gates docs should change before editing.",
            self.registry,
        )

        self.assertEqual(decision.family, RouteFamily.REPO_GUIDES)
        self.assertEqual(decision.preferred_agent_id, "repo-guides-change-surface")
        self.assertIn("repo-guides-change-surface", decision.selected_agent_ids)
        self.assertIn("repo-guides-navigation-role-guides", decision.selected_agent_ids)
        self.assertIn("repo-guides-evaluation-docs", decision.selected_agent_ids)
        self.assertIn("repo-guides-change-surface-triage", decision.selected_prompt_ids)
        self.assertIn("repo-guides-cross-reference-audit", decision.selected_prompt_ids)
        self.assertIn("repo-guides-evaluation-provenance", decision.selected_prompt_ids)
        self.assertIn("repo-guides-navigation", decision.selected_instruction_ids)
        self.assertIn("repo-guides-evaluation", decision.selected_instruction_ids)
        self.assertIn("github-readme", decision.selected_guidance_ids)

    def test_routes_rag_request_to_eval_core_and_rag_evaluator(self) -> None:
        decision = route_task(
            "What evaluation evidence should I rerun after an embedding and retrieval change in the RAG stack?",
            self.registry,
        )

        self.assertEqual(decision.family, RouteFamily.EVALUATION)
        self.assertIn("projectlens-eval-core", decision.selected_agent_ids)
        self.assertIn("projectlens-rag-evaluator", decision.selected_agent_ids)
        self.assertEqual(decision.preferred_agent_id, "projectlens-rag-evaluator")
        self.assertIn(ProvenanceLabel.PARTIAL, decision.provenance_labels)
        self.assertIn(ProvenanceLabel.REPO_MEASURED, decision.provenance_labels)

    def test_routes_chatbot_prompt_change_without_false_system_match(self) -> None:
        decision = route_task(
            "Evaluate the chatbot after a system prompt and persona change with clarification and jailbreak checks.",
            self.registry,
        )

        self.assertEqual(decision.family, RouteFamily.EVALUATION)
        self.assertEqual(decision.preferred_agent_id, "projectlens-chatbot-evaluator")
        self.assertIn("projectlens-chatbot-evaluator", decision.selected_agent_ids)
        self.assertNotIn("projectlens-system-evaluator", decision.selected_agent_ids)
        self.assertIn(ProvenanceLabel.MANUAL_SOURCE_MATERIAL, decision.provenance_labels)

    def test_classifier_request_warns_about_manual_only_execution(self) -> None:
        decision = route_task(
            "Can you run the classifier benchmark and refresh the fairness artifacts?",
            self.registry,
        )

        self.assertIn("projectlens-classifier-evaluator", decision.selected_agent_ids)
        self.assertIn(ProvenanceLabel.MANUAL_SOURCE_MATERIAL, decision.provenance_labels)
        self.assertTrue(any("manual/source-material only" in warning for warning in decision.warnings))

    def test_routes_agent_workflow_request_to_agent_evaluator(self) -> None:
        decision = route_task(
            "Review the policy creation agent workflow after an approval logic and action log change.",
            self.registry,
        )

        self.assertEqual(decision.family, RouteFamily.EVALUATION)
        self.assertEqual(decision.preferred_agent_id, "projectlens-agent-evaluator")
        self.assertIn("projectlens-agent-evaluator", decision.selected_agent_ids)
        self.assertIn(ProvenanceLabel.MANUAL_SOURCE_MATERIAL, decision.provenance_labels)

    def test_routes_system_request_with_roadmap_monitoring_warning(self) -> None:
        decision = route_task(
            "Assemble a whole-project go/no-go and living QA monitoring review for release readiness.",
            self.registry,
        )

        self.assertEqual(decision.family, RouteFamily.GOVERNANCE)
        self.assertEqual(decision.preferred_agent_id, "projectlens-system-evaluator")
        self.assertIn("projectlens-system-evaluator", decision.selected_agent_ids)
        self.assertIn(ProvenanceLabel.MANUAL_SOURCE_MATERIAL, decision.provenance_labels)
        self.assertIn(ProvenanceLabel.ROADMAP, decision.provenance_labels)
        self.assertTrue(any("roadmap-only" in warning for warning in decision.warnings))

    def test_cross_surface_request_prefers_eval_core_and_includes_skill_context(self) -> None:
        decision = route_task(
            "Map rerun scope after prompt, retrieval, and grounding changes across chatbot and RAG evaluation.",
            self.registry,
        )
        brief = compose_task_brief(decision, self.registry)

        self.assertEqual(decision.preferred_agent_id, "projectlens-eval-core")
        self.assertIn("projectlens-chatbot-evaluator", decision.selected_agent_ids)
        self.assertIn("projectlens-rag-evaluator", decision.selected_agent_ids)
        self.assertIn("Selected skill surfaces:", brief)
        self.assertIn("Selected agents: projectlens-eval-core, projectlens-rag-evaluator, projectlens-chatbot-evaluator", brief)
        self.assertIn("ProjectLens Chatbot Evaluator", brief)
        self.assertIn("ProjectLens RAG Evaluator", brief)
