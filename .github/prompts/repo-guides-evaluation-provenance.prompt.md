---
description: "Classify a ProjectLens evaluation claim, status summary, or metric table as repo-measured, manual/source-material, or roadmap/partial, and identify the evidence that should back it."
name: "Repo Guides Evaluation Provenance"
argument-hint: "Paste the evaluation claim, metric summary, or documentation snippet you want to classify."
agent: "agent"
tools: [read, search]
---
Classify the ProjectLens evaluation claim and map the evidence it should rely on.

- Use the local evaluation docs first: `.github/repo-guides/evaluation-framework.md`, `.github/repo-guides/testing/quality-gates.md`, `.github/repo-guides/testing/golden-sets-and-evidence.md`, and `.github/repo-guides/test-data-access.md`.
- Verify executability claims against `scripts/RAG_eval/rag_eval.py`, `scripts/document_processing/auto_ingest_documents.py`, `.github/workflows/unit-tests.yml`, and `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml`.
- Decide whether the claim is `repo-measured`, `manual/source-material`, `roadmap`, or `partial`.
- Identify the artifact names or repo outputs that should support the claim.
- Call out any mismatches or unsupported assertions.

Output sections:

1. `Provenance classification`
2. `Backing evidence`
3. `What is unsupported`
4. `Recommended wording`
