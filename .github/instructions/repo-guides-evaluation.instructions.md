---
description: "Use when editing ProjectLens repo-guides evaluation, testing, evidence, metric, or release-readiness docs."
name: "Repo-guides evaluation guardrails"
applyTo: ".github/repo-guides/evaluation-framework.md, .github/repo-guides/test-data-access.md, .github/repo-guides/testing/**, .github/repo-guides/performance-analysis.md, .github/repo-guides/release-governance.md, .github/repo-guides/role-guides/evaluator-guide.md, .github/docs/staged-mirrors/projectlens_evaluation_framework_runtime.txt, .github/docs/staged-mirrors/projectlens_evaluation_operations_runtime.txt"
---
# Repo-guides evaluation guardrails

- Keep `repo-measured`, `manual/source-material`, `roadmap`, and `partial` distinctions explicit. Do not blur them.
- Verify runnable executability claims against real repo surfaces such as `scripts/RAG_eval/rag_eval.py`, `scripts/document_processing/auto_ingest_documents.py`, and `.github/workflows/unit-tests.yml`.
- Use `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` only as a blueprint/example for documentation and future workflow-dispatch shape, not as proof of a checked-in runnable workflow.
- Keep canonical artifact names stable across the evaluation docs, evaluator guide, runtime mirrors, and evaluation skills.
- Do not invent runnable commands, CI paths, or datasets that are not backed by repo files.
- When you update thresholds, blockers, or current status language, review `quality-gates.md`, `performance-analysis.md`, and `release-governance.md` together so they do not drift.
- Treat the staged evaluation mirrors under `.github/docs/staged-mirrors/` as source-navigation summaries, not as the place to invent new policy or automation claims.
- Keep `.github/docs/staged-mirrors/` distinct from the repo-root `documents/` corpus; only the repo-root corpus feeds app ingestion and retrieval.
- Do not describe `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` as a checked-in runnable workflow under `.github/workflows/`.
