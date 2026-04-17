from __future__ import annotations

import json
import unittest
from pathlib import Path

from utils.copilot_sdk.tools import (
    DOCUMENT_INGESTION_MODULE,
    DOCUMENT_INGESTION_SOURCE,
    RAG_EVALUATION_MODULE,
    RAG_EVALUATION_SOURCE,
    IssueDraftParams,
    RAGEvaluationParams,
    _build_document_ingestion_command,
    _build_rag_evaluation_command,
    _draft_issue,
    _resolve_repo_path,
)


class TestCopilotSdkTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = Path(__file__).resolve().parents[3]

    def test_resolve_repo_path_rejects_parent_traversal(self) -> None:
        with self.assertRaises(ValueError):
            _resolve_repo_path(self.repo_root, "../escape.jsonl")

    def test_resolve_repo_path_accepts_absolute_repo_path(self) -> None:
        dataset = (self.repo_root / "scripts/RAG_eval/insurance_questions.jsonl").resolve()

        resolved = _resolve_repo_path(
            self.repo_root,
            str(dataset),
            label="RAG evaluation dataset",
            suffixes=(".jsonl",),
            must_exist=True,
        )

        self.assertEqual(resolved, dataset)

    def test_build_document_ingestion_command_uses_checked_in_surface(self) -> None:
        command, artifact_paths = _build_document_ingestion_command(self.repo_root)

        self.assertEqual(command[:3], [command[0], "-m", DOCUMENT_INGESTION_MODULE])
        self.assertIn("python", Path(command[0]).name)
        self.assertEqual(artifact_paths, [])
        self.assertEqual(str(DOCUMENT_INGESTION_SOURCE), "scripts/document_processing/auto_ingest_documents.py")

    def test_build_rag_evaluation_command_uses_checked_in_surface_and_artifact(self) -> None:
        params = RAGEvaluationParams(
            data_path="scripts/RAG_eval/insurance_questions.jsonl",
            persona="policyholder",
        )

        command, artifact_paths = _build_rag_evaluation_command(self.repo_root, params)

        self.assertEqual(command[:3], [command[0], "-m", RAG_EVALUATION_MODULE])
        self.assertEqual(
            command[3:],
            [
                "--data_path",
                "scripts/RAG_eval/insurance_questions.jsonl",
                "--persona",
                "policyholder",
            ],
        )
        self.assertEqual(artifact_paths, ["scripts/RAG_eval/insurance_eval.json"])
        self.assertEqual(str(RAG_EVALUATION_SOURCE), "scripts/RAG_eval/rag_eval.py")

    def test_build_rag_evaluation_command_rejects_missing_dataset(self) -> None:
        params = RAGEvaluationParams(data_path="scripts/RAG_eval/missing.jsonl", persona="broker")

        with self.assertRaisesRegex(ValueError, "does not exist"):
            _build_rag_evaluation_command(self.repo_root, params)

    def test_build_rag_evaluation_command_rejects_non_jsonl_dataset(self) -> None:
        params = RAGEvaluationParams(data_path="README.md", persona="broker")

        with self.assertRaisesRegex(ValueError, "suffixes"):
            _build_rag_evaluation_command(self.repo_root, params)

    def test_draft_issue_uses_expected_template_sections(self) -> None:
        payload = IssueDraftParams(
            template_id="evaluation-automation-gap",
            title="Add RAG eval automation",
            current_state="Only local execution exists.",
            desired_state="A reproducible workflow lane exists.",
            evidence=[".github/workflows/unit-tests.yml", "scripts/RAG_eval/rag_eval.py"],
        )

        parsed = json.loads(_draft_issue(payload))
        self.assertEqual(parsed["template_id"], "evaluation-automation-gap")
        self.assertIn("## Current state", parsed["body"])
        self.assertIn("scripts/RAG_eval/rag_eval.py", parsed["body"])
