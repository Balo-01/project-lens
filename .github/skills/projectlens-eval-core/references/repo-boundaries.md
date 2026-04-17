# ProjectLens Repo Boundaries

Use this file before claiming that an evaluation path is automated.

## Implemented Today

- `python3 -m unittest discover utils/usage/tests`
- `pytest utils/usage/tests -q --junitxml=test-results/usage-unit-tests.xml`
- `python -m scripts.RAG_eval.rag_eval --data_path <jsonl> --persona <policyholder|prospect|broker>`

## Partial Or Blocked

- `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` is present but not fully runnable as committed.
- The workflow references missing helpers:
  - `scripts/ci/init_pgvector.py`
  - `scripts/ci/summarize_rag_eval.py`

## Manual Or Source-Material Only

- Chatbot golden-set execution
- Classifier golden-set execution
- Agent golden-set execution
- Whole-project benchmark roll-up

## Ingestion Limit

- `scripts/document_processing/auto_ingest_documents.py` scans only top-level `documents/*.pdf` and `documents/*.txt`.
- Raw Confluence exports under `tmp/` are not automatically ingested into the retrieval corpus.

## Reporting Rule

- Use `repo-measured` only for outputs produced from real repo commands or workflows run in this repo.
- Use `manual/source-material` for Confluence-defined suites and artifact templates that do not have a repo-native runner.
- Use `roadmap` or `partial` for intended workflows that are checked in but incomplete.
