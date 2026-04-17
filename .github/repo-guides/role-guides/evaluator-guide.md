# Evaluator Guide

Use this guide as the repo-accurate starting point for evaluation work. Read the local repo-guides docs first, then open the corresponding Confluence source pages only when you need the original tables, example artifacts, or historical context.

## Read This First

1. [Evaluation Framework](../evaluation-framework.md) - evaluation dimensions, artifact names, and how evidence is interpreted.
2. [Golden Sets and Evidence Model](../testing/golden-sets-and-evidence.md) - how source golden sets, artifact pages, and benchmark roll-ups fit together in practice.
3. [Testing Quality Gates](../testing/quality-gates.md) - current thresholds, blockers, and evidence expectations.
4. [Test Data Access](../test-data-access.md) - where the runnable datasets, staged mirrors, normalized source bundle, and raw Confluence inputs live.
5. [Testing Automation Roadmap](../testing/automation-roadmap.md) - what is automated now versus still manual or only planned.

Use the corresponding Confluence pages after the five docs above when you need source-level detail:

- `883720262` - The Evaluation Framework
- `713916774` - AI Evaluation Plan
- `713916777` - Testing Methodologies
- `715620988` - Project Evaluation Strategy
- `738886005` - Whole Project Metrics
- `828473689` - 01 Chatbot Golden Set
- `828473692` - 02 RAG Golden Set
- `828473694` - 03 Classifier Golden Set
- `828473697` - 04 AI Agents Golden Set
- `828473422` - 00 Governance Release Gates
- `735543479` - Full Project Evaluation Benchmark
- `828474912` - RAG Evaluation Artifacts
- `828474931` - Classifier Evaluation Artifacts
- `828474940` - AI Agents Evaluation Artifacts

## Signal Labels To Use In Reports

Keep these labels explicit in every evaluation handoff:

- **Repo-measured** - produced by a runnable repo command or workflow in the current snapshot
- **Manual / source-material** - derived from source pages or evaluator-filled artifacts
- **Partial** - a real repo surface exists, but it does not cover the full source-defined evaluation pack
- **Roadmap** - planned automation or monitoring that does not exist yet

## What You Can Run Today

### 1. Lightweight unit checks

Implemented and already wired into CI:

- Workflow: `.github/workflows/unit-tests.yml`
- Scope: `utils/usage/tests/`
- Concrete file in scope: `utils/usage/tests/test_usage_calculator.py`
- CI command:

```bash
pytest utils/usage/tests -q --junitxml=test-results/usage-unit-tests.xml
```

A simple local alternative from the repo instructions is:

```bash
python3 -m unittest discover utils/usage/tests
```

Use this suite as a quick baseline check. It is a real test gate, but it only covers the usage-calculation utilities, not end-to-end chatbot, RAG, classifier, or agent behavior.

### 2. Retrieval-corpus staging helper

There is one real ingestion helper that matters for retrieval-dependent evaluation:

- Runner: `scripts/document_processing/auto_ingest_documents.py`
- Practical command:

```bash
python -m scripts.document_processing.auto_ingest_documents
```

Boundary notes:

- It scans only top-level `documents/*.pdf` and `documents/*.txt`.
- It updates the retrieval corpus in the database; it does **not** itself generate evaluation scores.
- It does **not** ingest `.github/docs/staged-mirrors/`, `.github/docs/evaluation-framework/`, or raw Confluence exports directly.

### 3. Local RAG evaluation and blocked workflow surface

The repo contains one real evaluator CLI plus one checked-in workflow surface that is currently blocked:

- Real runner: `scripts/RAG_eval/rag_eval.py`
- Intended/manual/blocked workflow surface: `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml`
- Supported personas: `policyholder`, `prospect`, `broker`
- Default runnable dataset: `scripts/RAG_eval/insurance_questions.jsonl`

Important boundary checks:

- The checked-in workflow is **not** a complete runnable CI path today. It references missing helpers: `scripts/ci/init_pgvector.py` and `scripts/ci/summarize_rag_eval.py`.
- `scripts/document_processing/auto_ingest_documents.py` currently scans only top-level `documents/*.pdf` and `documents/*.txt`.
- The normalized source bundle at `.github/docs/evaluation-framework/` and the staged mirrors under `.github/docs/staged-mirrors/` are reference surfaces, not auto-ingested corpus inputs.
- Raw Confluence exports from the evaluation space are therefore evaluator source material, not automatically ingested retrieval data.
- No `.github/workflows/rag-evaluation.yml` exists in the current repo snapshot; the reviewed workflow-shaped surface is the example blueprint under `.github/repo-guides/automation/`.

Practical local flow:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m scripts.document_processing.auto_ingest_documents
python -m scripts.RAG_eval.rag_eval \
  --data_path scripts/RAG_eval/insurance_questions.jsonl \
  --persona policyholder
```

This requires the usual app environment variables, including `OPENAI_API_KEY`, plus a reachable Postgres/pgvector database that has already been initialized outside the missing `scripts/ci/init_pgvector.py` helper.

### 4. Repo surfaces to treat correctly

| Surface | What it is | How to use it |
| --- | --- | --- |
| `.github/workflows/unit-tests.yml` | Real PR/push automation | Fast baseline only |
| `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` | Intended/manual/blocked workflow surface | Use it for the intended inputs and step shape, but do not treat it as runnable while the referenced `scripts/ci/*.py` helpers are missing |
| `scripts/RAG_eval/rag_eval.py` | Real local CLI | Use with `insurance_questions.jsonl` or another valid JSONL dataset |
| `scripts/document_processing/auto_ingest_documents.py` | Real ingestion helper | Only ingests top-level `documents/`; it does not read `.github/docs/staged-mirrors/`, `.github/docs/evaluation-framework/`, or raw Confluence exports directly |
| `tests/test.py` | Exploratory/manual script | Not a CI gate and not a standard evaluator runner |
| `tests/test_search.py` | Exploratory/manual script | Uses live embeddings/DB access; not a release-quality test workflow |
| `utils/usage/tests/test_usage_calculator.py` | Real unit-test module | Included in the lightweight suite |

## What Is Still Manual or Source-Material Only

The Confluence export is broader than the automation in this repo.

- **Chatbot evaluation** is still driven by Confluence page `828473689` ("01 Chatbot Golden Set"). There is no repo runner that executes those conversations automatically.
- **RAG golden-set evaluation** exists as travel-only source material in Confluence page `828473692` ("02 RAG Golden Set"), but the runnable repo dataset today is `scripts/RAG_eval/insurance_questions.jsonl`, which is mixed-domain and much smaller.
- **Classifier evaluation** has a real golden-set source in Confluence page `828473694` ("03 Classifier Golden Set"), but it is still manual / source-material rather than backed by a repo runner.
- **AI-agent evaluation** has a real golden-set source in Confluence page `828473697` ("04 AI Agents Golden Set"), but it is still manual / source-material rather than backed by a repo runner.
- The checked-in **RAG GitHub Actions workflow** is incomplete as committed because the referenced `scripts/ci/init_pgvector.py` and `scripts/ci/summarize_rag_eval.py` files are absent.
- **The `.github` evaluation mirrors are not auto-ingested** by the current ingestion script. If you want content from `.github/docs/evaluation-framework/`, `.github/docs/staged-mirrors/`, or raw Confluence exports to influence retrieval, it must first be promoted into top-level `documents/` outside the current checked-in evaluator path.
- **Classifier evaluation** and **AI-agent evaluation** are documented through artifact pages and framework guidance, not implemented repo runners.
- **Whole-project metrics** in Confluence page `738886005` ("Whole Project Metrics") should be treated carefully. That page includes example scorecard values and explicitly says to replace example results with measured values where different.
- **Project evaluation strategy** in Confluence page `715620988` ("Project Evaluation Strategy") is useful historical context, but it describes a manual Excel/Zephyr/Jira process rather than the repo's current automation boundary.

## Artifact Checklist

Collect the artifacts that actually exist today, then add manual evidence where automation stops.

| Track | Artifact to collect | Source |
| --- | --- | --- |
| Unit checks | `test-results/usage-unit-tests.xml` | `unit-tests.yml` or local `pytest ... --junitxml ...` run |
| RAG evaluation | `scripts/RAG_eval/insurance_eval.json` | `scripts/RAG_eval/rag_eval.py` output |
| Manual chatbot review | Annotated golden-set results, failure notes, screenshots/transcripts | Confluence page `828473689` ("01 Chatbot Golden Set") |
| Manual RAG review | Retrieval Audit Log, Sufficiency Log, Faithfulness Log, Grounding Alignment Log | Confluence page `828474912` ("RAG Evaluation Artifacts") |
| Manual classifier review | Completed classifier golden-set table, predicted labels/confidence, Edge Case Log, Dataset Risk Log, Bias Log, Calibration Matrix, Mitigation Log | Confluence pages `828473694` ("03 Classifier Golden Set") and `828474931` ("Classifier Evaluation Artifacts") |
| Manual agent/system review | Completed agent golden-set table, conversation trace, action log, End-to-End Scenario Logs, Agent Reliability Report, Failure Propagation Map, Capstone QA Report, Living QA Playbook, System Risk Matrix | Confluence pages `828473697` ("04 AI Agents Golden Set"), `828474940` ("AI Agents Evaluation Artifacts"), and `735543479` ("Full Project Evaluation Benchmark") |

The workflow YAML references extra summary/log handling, but you should not plan around those outputs until the missing `scripts/ci` helpers are restored.

## Recommended Evaluator Workflow

1. Read the five local docs in the order listed above.
2. Run the lightweight unit suite to confirm the repo baseline is healthy.
3. If you are evaluating retrieval or grounding, use the local `rag_eval.py` CLI and treat `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` as a partial template until the missing `scripts/ci` helpers are restored.
4. For chatbot, classifier, and agent work, start from the relevant Confluence golden set, fill the linked artifact logs, and treat the downstream dashboard/governance pages as the place where release decisions are summarized.
5. Package the evidence with the exact commit, persona, dataset path, and environment used.
6. When citing scores from Confluence, label them as imported/manual values unless you measured them from this repo run.

## Scope Guidance By Evaluation Track

| Track | Start here | What is repo-measured today | What still needs manual / source-material evidence |
| --- | --- | --- | --- |
| **Chatbot** | `828473689` plus local framework/golden-set docs | No repo-native golden-set runner | Prompt robustness, conversation quality, adversarial/safety evidence, benchmark roll-up |
| **RAG** | `scripts/RAG_eval/rag_eval.py` plus `828473692` / `828474912` when deeper review is needed | `insurance_eval.json` from the local CLI; latency and DeepEval metrics per case | Travel golden set, retrieval audit artifacts, source-attribution and sufficiency review, benchmark roll-up |
| **Classifier** | `828473694` / `828474931` | No repo-native classifier runner | Labels, confidence or confusion evidence, fairness/calibration logs, mitigation log, benchmark roll-up |
| **AI Agent / System** | `828473697`, `828474940`, `735543479`, `738886005` | No repo-native agent or system benchmark runner | Conversation trace, action log, fault-injection review, HITL evidence, failure propagation, system scorecard |

## Reporting Notes

When you hand results back to the team, include:

- exact command or workflow used
- dataset path
- persona used for RAG runs
- generated artifacts
- any manual logs filled from the Confluence artifact pages
- blockers, caveats, and whether the result is repo-measured, manual/source-material, partial, or roadmap-only
