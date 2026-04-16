# ProjectLens RAG Runbook

Use this file when the request is executable in the current repo.

## Prerequisites

- `.env` values are available, including `OPENAI_API_KEY`
- the Postgres or pgvector service is reachable
- the target dataset is a valid JSONL file

## Runnable Commands

Optional ingestion:

```bash
python -m scripts.document_processing.auto_ingest_documents
```

Evaluation:

```bash
python -m scripts.RAG_eval.rag_eval --data_path scripts/RAG_eval/insurance_questions.jsonl --persona policyholder
```

## Supported Personas

- `policyholder`
- `prospect`
- `broker`

## Reporting Requirements

- report the exact command used
- report the dataset path
- report the persona
- report the output JSON path
- report blockers if the run could not complete

## Boundary Notes

- `scripts/RAG_eval/insurance_questions.jsonl` is mixed-domain, not the travel-only source golden set
- `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` is not a complete runnable CI path as committed
- raw Confluence exports are not auto-ingested by the current ingestion helper
