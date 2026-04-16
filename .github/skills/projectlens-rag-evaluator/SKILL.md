---
name: projectlens-rag-evaluator
description: "Run and review ProjectLens RAG evaluation using the repo's real executable surfaces. Use when assessing retrieval quality, sufficiency, grounding, faithfulness, citation correctness, corpus changes, chunking changes, embedding or reranking changes, or RAG benchmark results."
---

# ProjectLens RAG Evaluator

Use this skill for RAG-specific evaluation. Prefer the repo-local RAG CLI when the request is executable, then fill the remaining evidence gaps with manual review.

## Quick Start

1. Read `projectlens-eval-core` first.
2. Read `.github/repo-guides/test-data-access.md` and `.github/repo-guides/testing/quality-gates.md`.
3. Load [references/rag-runbook.md](references/rag-runbook.md) before running the CLI.
4. Load [references/rag-artifact-gap.md](references/rag-artifact-gap.md) before reporting the result.
5. Keep the distinction between the mixed-domain repo dataset and the travel-only source golden set explicit.

## Run The Repo Surface

Use the real repo entry points:

- optional ingestion: `python -m scripts.document_processing.auto_ingest_documents`
- evaluation run: `python -m scripts.RAG_eval.rag_eval --data_path <jsonl> --persona <policyholder|prospect|broker>`

If prerequisites are missing, state the blocker instead of pretending the run completed.

## Review The Output

Inspect:

- retrieved context quality
- sufficiency of the retrieved evidence
- groundedness and hallucination risk
- citation or attribution correctness
- summary metrics from `insurance_eval.json`

## Respect The Boundary

- Treat `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` as partial or blocked until the missing `scripts/ci` helpers are restored.
- Do not claim that raw Confluence exports were ingested unless they were separately staged into top-level `documents/`.
- Do not claim that the repo CLI executes the travel-insurance source golden set directly.

## Return The Result

Always return:

1. command used
2. dataset path
3. persona used
4. generated artifact path
5. measured summary
6. manual evidence still required
7. provenance labels for every signal

## Reference Map

- [references/rag-runbook.md](references/rag-runbook.md): runnable commands and prerequisites
- [references/rag-artifact-gap.md](references/rag-artifact-gap.md): what the JSON covers versus what still needs manual evidence
