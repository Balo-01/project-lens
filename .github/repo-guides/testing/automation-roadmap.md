# Testing Automation Roadmap

This roadmap separates what is already automated in the repo from what still exists only as Confluence source material or future work.

Use the status words literally on this page:

- **Repo-measured** - runnable from checked-in repo files now
- **Partial** - some checked-in support exists, but the end-to-end path or artifact pack is incomplete
- **Manual / source-material** - evaluator-driven guidance or evidence with no comparable repo runner
- **Roadmap** - proposed work only

## Implemented Today

| Track | Status | Entry point | Trigger | Artifacts |
| --- | --- | --- | --- | --- |
| Lightweight unit tests | Repo-measured | `.github/workflows/unit-tests.yml` / `PYTHONPATH=. pytest utils/usage/tests utils/copilot_sdk/tests -q --junitxml=test-results/usage-unit-tests.xml` | Pull requests and pushes to `main` | `test-results/usage-unit-tests.xml` |
| RAG evaluation CLI | Repo-measured | `python -m scripts.RAG_eval.rag_eval --data_path <jsonl> --persona <policyholder|prospect|broker>` | Local/manual run | `scripts/RAG_eval/insurance_eval.json` |
| Document ingestion helper | Repo-measured | `python -m scripts.document_processing.auto_ingest_documents` | Local/manual run before retrieval-dependent evaluation when the top-level `documents/` corpus changed | Updates the retrieval corpus in the database; no standalone evaluation artifact |
| RAG workflow file | Partial | `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` | `workflow_dispatch` | References missing `scripts/ci/init_pgvector.py` and `scripts/ci/summarize_rag_eval.py`, so do not treat it as a complete runnable CI path |

### Current automation boundary

- The only automated CI gate that runs cleanly from checked-in repo files today is the lightweight unit-test lane covering `utils/usage/tests/` plus the read-only `.github` routing tests under `utils/copilot_sdk/tests/`.
- The only repo-provided evaluator runner that is complete as committed is the local RAG CLI in `scripts/RAG_eval/rag_eval.py`.
- There is **no checked-in `.github/workflows/rag-evaluation.yml`** in the current repo snapshot; the only RAG workflow-shaped file reviewed here is the example blueprint under `.github/repo-guides/automation/`.
- The checked-in RAG workflow file is an intended/manual workflow surface, but it does not currently form a complete end-to-end path because the referenced `scripts/ci` helpers are missing.
- `scripts/document_processing/auto_ingest_documents.py` scans only the top-level `documents/` folder; it does not ingest `.github/docs/staged-mirrors/`, `.github/docs/evaluation-framework/`, or raw Confluence exports directly.
- `tests/test.py` and `tests/test_search.py` are exploratory scripts, not release gates.

## Manual or Source-Material Only Today

These areas are backed by Confluence pages, but not by implemented repo runners:

- **Chatbot golden-set automation** - source material in Confluence page `828473689` ("01 Chatbot Golden Set")
- **Travel-aligned RAG golden-set automation** - source material in Confluence page `828473692` ("02 RAG Golden Set"); today's runnable repo dataset is `scripts/RAG_eval/insurance_questions.jsonl`
- **Confluence-export and staged-mirror ingestion into evaluation runs** - still manual/source-material because the current ingestion helper reads only top-level `documents/`
- **Classifier automation** - golden-set source in Confluence page `828473694` ("03 Classifier Golden Set") plus artifact definitions in page `828474931` ("Classifier Evaluation Artifacts")
- **AI-agent automation** - golden-set source in Confluence page `828473697` ("04 AI Agents Golden Set") plus artifact definitions in page `828474940` ("AI Agents Evaluation Artifacts")
- **Scheduled drift monitoring / living QA monitors** - framework concept, not an implemented workflow
- **Unified go/no-go pipeline** - still manual/document-driven through source-material dashboards, benchmarks, and governance pages

## Near-Term Automation Targets

1. Restore or replace `scripts/ci/init_pgvector.py` and `scripts/ci/summarize_rag_eval.py` so the checked-in RAG workflow matches the real local CLI path.
2. Decide whether the normalized source bundle in `.github/docs/evaluation-framework/` and the staged mirrors in `.github/docs/staged-mirrors/` should remain reference-only surfaces or gain an explicit promotion path into top-level `documents/`.
3. Add a repo runner for the travel-focused RAG golden set and emit the artifact shapes described in Confluence page `828474912` ("RAG Evaluation Artifacts").
4. Add chatbot, classifier, and agent runners aligned with their Confluence golden sets and artifact pages.
5. Add scheduled monitoring only after datasets, thresholds, and artifact expectations stabilize.

## Roadmap By Evaluation Pack

This keeps the source packs, current repo surface, and next automation move aligned without overstating what exists.

| Pack | Current state | What is missing for parity with the source model | Next safe roadmap step |
| --- | --- | --- | --- |
| **Chatbot** | Manual / source-material only | Repo-owned golden dataset, repeated-run harness, prompt-robustness artifacts, adversarial/safety evidence capture | Promote a stable chatbot dataset into the repo and define artifact outputs using the canonical chatbot evidence names |
| **RAG** | Partial: runnable CLI plus blocked workflow blueprint | Travel-golden-set dataset, workflow helper scripts, richer artifact summarization, clearer benchmark roll-up | Restore the missing workflow helpers and add repo-owned artifact summarization around `insurance_eval.json` |
| **Classifier** | Manual / source-material only | Repo dataset, runner, confusion/fairness/calibration evidence emitters, benchmark roll-up | Add a classifier runner only after the label set and artifact templates are stabilized in repo-owned files |
| **AI Agent / System** | Manual / source-material only | Trace capture, tool/action logging, fault-injection cases, HITL evidence capture, failure-propagation roll-up | Start with trace and action-log capture before promising benchmark automation or executive go/no-go computation |
| **Governance / Living QA** | Roadmap only | Cross-module artifact aggregation, risk-matrix maintenance, monitoring cadence, escalation automation | Defer until module datasets and artifact schemas are stable enough to support trustworthy roll-ups |

## Documentation Rule

When documenting evaluation automation in this repo, keep the categories explicit:

- **Implemented** - real commands or workflows that exist in the repository now
- **Manual / source-material** - Confluence guidance, tables, or templates used by evaluators
- **Roadmap** - proposed automation that is not yet runnable

Do not imply the existence of repo commands that are not backed by workflow files or Python entry points.
