from __future__ import annotations

import asyncio
import os
from pathlib import Path
import sys
from typing import Literal

from config.config import RagevalConfig
from pydantic import BaseModel, Field

from .models import CommandExecutionResult, IssueDraft


class EmptyParams(BaseModel):
    pass


class RAGEvaluationParams(BaseModel):
    data_path: str = Field(description="Path to the JSONL dataset inside the repo root.")
    persona: Literal["policyholder", "prospect", "broker"] = Field(
        default="policyholder",
        description="Persona used for the evaluation run.",
    )


class IssueDraftParams(BaseModel):
    template_id: Literal["evaluation-automation-gap", "repo-guides-drift", "bug-report"] = Field(
        description="The existing issue template to draft."
    )
    title: str = Field(description="Issue title without the template prefix.")
    current_state: str = Field(description="Describe the current observed state or gap.")
    desired_state: str | None = Field(
        default=None,
        description="Describe the intended outcome when applicable.",
    )
    evidence: list[str] = Field(
        default_factory=list,
        description="Repo paths, artifacts, or notes that support the issue.",
    )


DOCUMENT_INGESTION_MODULE = "scripts.document_processing.auto_ingest_documents"
DOCUMENT_INGESTION_SOURCE = Path("scripts/document_processing/auto_ingest_documents.py")
RAG_EVALUATION_MODULE = "scripts.RAG_eval.rag_eval"
RAG_EVALUATION_SOURCE = Path("scripts/RAG_eval/rag_eval.py")
RAG_EVALUATION_ARTIFACT = Path(RagevalConfig.OUTPUT_PATH)


async def _run_command(
    command: list[str],
    repo_root: Path,
    *,
    description: str,
    surface_module: str,
    surface_path: str,
    artifact_paths: list[str] | None = None,
    env: dict[str, str] | None = None,
) -> str:
    process = await asyncio.create_subprocess_exec(
        *command,
        cwd=str(repo_root),
        env=None if env is None else {**os.environ, **env},
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    result = CommandExecutionResult(
        description=description,
        surface_module=surface_module,
        surface_path=surface_path,
        command=command,
        exit_code=process.returncode,
        stdout=stdout.decode("utf-8", errors="replace"),
        stderr=stderr.decode("utf-8", errors="replace"),
        artifact_paths=artifact_paths or [],
    )
    return result.model_dump_json(indent=2)


def _resolve_repo_path(
    repo_root: Path,
    value: str,
    *,
    label: str = "path",
    suffixes: tuple[str, ...] | None = None,
    must_exist: bool = False,
) -> Path:
    candidate = (repo_root / value).resolve()
    candidate.relative_to(repo_root.resolve())
    if suffixes and candidate.suffix not in suffixes:
        expected = ", ".join(suffixes)
        raise ValueError(f"{label} must use one of these suffixes: {expected}.")
    if must_exist and not candidate.exists():
        raise ValueError(f"{label} does not exist: {value}")
    return candidate


def _repo_relative_path(repo_root: Path, value: str | Path, *, label: str = "path") -> str:
    candidate = _resolve_repo_path(repo_root, str(value), label=label)
    return str(candidate.relative_to(repo_root.resolve()))


def _build_document_ingestion_command(repo_root: Path) -> tuple[list[str], list[str]]:
    _resolve_repo_path(repo_root, DOCUMENT_INGESTION_SOURCE, label="document ingestion entrypoint", must_exist=True)
    return [sys.executable, "-m", DOCUMENT_INGESTION_MODULE], []


def _build_rag_evaluation_command(repo_root: Path, params: RAGEvaluationParams) -> tuple[list[str], list[str]]:
    data_path = _resolve_repo_path(
        repo_root,
        params.data_path,
        label="RAG evaluation dataset",
        suffixes=(".jsonl",),
        must_exist=True,
    )
    _resolve_repo_path(repo_root, RAG_EVALUATION_SOURCE, label="RAG evaluation entrypoint", must_exist=True)
    artifact_path = _repo_relative_path(repo_root, RAG_EVALUATION_ARTIFACT, label="RAG evaluation artifact")
    return [
        sys.executable,
        "-m",
        RAG_EVALUATION_MODULE,
        "--data_path",
        str(data_path.relative_to(repo_root.resolve())),
        "--persona",
        params.persona,
    ], [artifact_path]


def build_issue_draft(params: IssueDraftParams) -> IssueDraft:
    evidence_lines = "\n".join(f"- {item}" for item in params.evidence) or "- None provided"

    if params.template_id == "evaluation-automation-gap":
        body = (
            f"## Current state\n{params.current_state}\n\n"
            f"## Desired state\n{params.desired_state or 'Not provided'}\n\n"
            f"## Supporting references\n{evidence_lines}\n"
        )
    elif params.template_id == "repo-guides-drift":
        body = (
            f"## What is out of date?\n{params.current_state}\n\n"
            f"## What should it say instead?\n{params.desired_state or 'Not provided'}\n\n"
            f"## Who or what is affected?\n{evidence_lines}\n"
        )
    else:
        body = (
            f"## What happened?\n{params.current_state}\n\n"
            f"## What did you expect to happen?\n{params.desired_state or 'Not provided'}\n\n"
            f"## Logs, screenshots, or references\n{evidence_lines}\n"
        )

    return IssueDraft(template_id=params.template_id, title=params.title, body=body)


def _draft_issue(params: IssueDraftParams) -> str:
    return build_issue_draft(params).model_dump_json(indent=2)


def build_custom_tools(repo_root: Path) -> list[object]:
    from copilot import define_tool

    @define_tool(description="Run the lightweight unit-test lane for utils/usage/tests and utils/copilot_sdk/tests.")
    async def run_usage_unit_tests(_: EmptyParams) -> str:
        (repo_root / "test-results").mkdir(exist_ok=True)
        return await _run_command(
            [
                sys.executable,
                "-m",
                "pytest",
                "utils/usage/tests",
                "utils/copilot_sdk/tests",
                "-q",
                "--junitxml=test-results/usage-unit-tests.xml",
            ],
            repo_root,
            description="Run the checked-in lightweight unit-test lane for usage and Copilot SDK helpers.",
            surface_module="pytest",
            surface_path="utils/usage/tests",
            artifact_paths=["test-results/usage-unit-tests.xml"],
            env={"PYTHONPATH": "."},
        )

    @define_tool(description="Run the checked-in top-level ingestion helper for repo-root documents/*.pdf and documents/*.txt.")
    async def run_document_ingestion(_: EmptyParams) -> str:
        command, artifact_paths = _build_document_ingestion_command(repo_root)
        return await _run_command(
            command,
            repo_root,
            description="Sync the live runtime corpus by ingesting top-level PDF and TXT files from documents/.",
            surface_module=DOCUMENT_INGESTION_MODULE,
            surface_path=str(DOCUMENT_INGESTION_SOURCE),
            artifact_paths=artifact_paths,
        )

    @define_tool(description="Run the checked-in RAG evaluation CLI against a repo-local JSONL dataset and emit the configured JSON artifact.")
    async def run_rag_evaluation(params: RAGEvaluationParams) -> str:
        command, artifact_paths = _build_rag_evaluation_command(repo_root, params)
        return await _run_command(
            command,
            repo_root,
            description="Execute the checked-in RAG evaluation CLI with a validated repo-local dataset and persona.",
            surface_module=RAG_EVALUATION_MODULE,
            surface_path=str(RAG_EVALUATION_SOURCE),
            artifact_paths=artifact_paths,
        )

    @define_tool(description="Draft a structured issue body using one of the existing .github issue-template shapes.")
    async def draft_issue_report(params: IssueDraftParams) -> str:
        return _draft_issue(params)

    return [
        run_usage_unit_tests,
        run_document_ingestion,
        run_rag_evaluation,
        draft_issue_report,
    ]
