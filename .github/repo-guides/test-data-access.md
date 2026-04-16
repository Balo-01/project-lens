# Test Data Access Guide

This page lists the real evaluation inputs and outputs available in the repository today, plus the raw Confluence source pages that still drive manual evaluation work. It intentionally avoids fictional parser code and non-existent runner commands.

Use [Golden Sets and Evidence Model](testing/golden-sets-and-evidence.md) when you need the operational rules for running the source golden sets and turning those runs into artifact evidence and benchmark status.

Provenance labels used below:

- **Repo-measured** - path exists in the repo and maps directly to a runnable command or generated artifact
- **Staged mirror** - human-maintained assistant/source-navigation material kept in the repo, but outside the current active ingestion path unless separately promoted into top-level `documents/`
- **Manual / source-material** - evaluator-facing reference pages, artifact templates, or scorecards
- **Partial** - some repo support exists, but it does not cover the full source-defined workflow

## Repo-Native Evaluation Data

These are the files that map directly to runnable commands or workflow artifacts.

| Path | Type | Role today | Notes |
| --- | --- | --- | --- |
| `scripts/RAG_eval/insurance_questions.jsonl` | Runnable dataset | Input to `scripts/RAG_eval/rag_eval.py`; also the default dataset named in `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` | Contains 11 question/expected-answer pairs across household, car, travel, and general insurance topics |
| `scripts/RAG_eval/insurance_eval.json` | Generated artifact | Machine-readable output from `rag_eval.py` | Created after a successful RAG evaluation run |
| `test-results/usage-unit-tests.xml` | Generated artifact | JUnit XML from `.github/workflows/unit-tests.yml` | Exists after a CI run or local `pytest ... --junitxml ...` execution |

## Staged Evaluation Mirror Documents

These are not golden sets or measured scorecards. They exist in the repo as staged assistant/source-navigation summaries under `.github/docs/staged-mirrors/`, not top-level `documents/`, so the checked-in ingestion helper does not consume them automatically.

| Path | Type | Role today | Notes |
| --- | --- | --- | --- |
| `.github/docs/staged-mirrors/projectlens_evaluation_framework_runtime.txt` | Staged mirror | Retrieval-friendly restatement of the evaluation framework | Present in the repo, but outside the current top-level `documents/*.txt` ingestion scan; not a measured artifact |
| `.github/docs/staged-mirrors/projectlens_evaluation_operations_runtime.txt` | Staged mirror | Retrieval-friendly restatement of operating guidance, evidence flow, and evaluation execution | Present in the repo, but outside the current top-level `documents/*.txt` ingestion scan; not a golden set or benchmark result |

## Normalized Source-Docs Bundle

The moved evaluation source bundle is normalized to `.github/docs/evaluation-framework/`. Use that path for staged source navigation instead of older `docs/summary`, `docs/pdf`, `docs/markdown`, or pre-normalization spaced-path references.

- This bundle is a **reference/source-navigation surface**, not a measured artifact.
- It is distinct from `.github/docs/staged-mirrors/`, which holds staged runtime mirrors.
- It is also distinct from top-level `documents/`, which is the only checked-in corpus surface the current ingestion helper scans automatically.

Related repo surfaces worth understanding:

- `scripts/RAG_eval/rag_eval.py` is the actual RAG evaluation CLI.
- `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` is a checked-in intended/manual workflow surface, but it is blocked as committed because it references missing `scripts/ci/init_pgvector.py` and `scripts/ci/summarize_rag_eval.py`.
- `scripts/document_processing/auto_ingest_documents.py` currently scans only top-level `documents/*.pdf` and `documents/*.txt`.
- `.github/docs/evaluation-framework/` and `.github/docs/staged-mirrors/` are staged `.github` surfaces for source navigation and assistant mirrors; they are not auto-ingested by the current helper.
- Raw Confluence export pages are not automatically ingested by that script.
- `tests/test.py` and `tests/test_search.py` are exploratory scripts, not curated datasets or standard evaluator runners.
- `utils/usage/tests/test_usage_calculator.py` is a real automated unit-test module, but it is not a golden set.

## Raw Confluence Inventory

All source pages below come from the ProjectLens Confluence export set rooted at Confluence page `712933706`. In repo-local navigation, the normalized bundle path for that material is `.github/docs/evaluation-framework/`.

### Framework and planning sources

| Confluence page | Role | How evaluators should use it | Caveat |
| --- | --- | --- | --- |
| **The Evaluation Framework** (page `883720262`) | Canonical artifact and dimension taxonomy | Use it to interpret artifact names, evaluation dimensions, and evidence expectations across chatbot, RAG, classifier, and agents | Framework source material, not an executable runner |
| **AI Evaluation Plan** (page `713916774`) | Evaluation lifecycle and planning context | Use it to understand how module-level and system-level evaluation were intended to fit together | Strategy source, not repo automation |
| **Testing Methodologies** (page `713916777`) | Candidate methodologies such as RAGAS, BLEU, ROUGE, METEOR, BERTScore, and manual review | Use it to understand evaluation methods referenced in the source material | Method suggestions do not mean the repo implements every method |
| **Project Evaluation Strategy** (page `715620988`) | Historical/manual QA process | Use it for background on manual evaluation expectations and release governance | Explicitly manual: Excel/Zephyr/Jira oriented, not the repo's current automation boundary |
| **Whole Project Metrics** (page `738886005`) | Consolidated scorecard and go/no-go framing | Use it as a reporting template and historical example | The page says to replace example results with measured values where different |

### Benchmark and governance sources

| Confluence page | Type | What it contains | Practical use today |
| --- | --- | --- | --- |
| **00 Governance & Release Gates** (page `828473422`) | Governance routing | Top-level release-gate framing and navigation into module benchmark pages | Use as manual/source-material navigation, not as a repo-computed gate |
| **Module Checklists** (page `828473425`) | Governance routing | Links and checklist framing for module benchmark review | Mostly a navigation aid in the extracted material |
| **01 Chatbot - Go / No-Go evaluation benchmark** (page `731611454`) | Benchmark | Chatbot threshold roll-up and blocker framing | Manual/source-material benchmark for chatbot decisions |
| **02 RAG - Go/No-Go evaluation benchmark** (page `735543445`) | Benchmark | RAG threshold roll-up and blocker framing | Manual/source-material benchmark; do not confuse with the local RAG CLI output |
| **03 Classifier Go/No-go evaluation benchmark** (page `735543453`) | Benchmark | Classifier threshold roll-up and blocker framing | Manual/source-material benchmark only |
| **04 AI Agents - Go/No-go evaluation benchmark** (page `735543465`) | Benchmark | Agent threshold roll-up and blocker framing | Manual/source-material benchmark only |
| **Full project evaluation benchmark** (page `735543479`) | System benchmark | End-to-end success, propagation, compliance, and monitoring expectations | Manual/source-material system roll-up |
| **System Go/No-Go** (page `828473681`) | Governance recommendation | Recommended insurance-specific thresholds and system release logic | Recommendation layer; not a repo-enforced workflow |

### Component datasets and artifact pages

| Confluence page | Type | What it contains | Practical use today |
| --- | --- | --- | --- |
| **06 Golden Set** (page `828473687`) | Golden-set index | Umbrella page that groups the chatbot, RAG, classifier, and AI-agent golden sets | Use as the navigation starting point when you need the golden-set family, not as a runnable dataset by itself |
| **01 Chatbot Golden Set** (page `828473689`) | Golden set | Small fixed travel-insurance chatbot conversations covering robustness, conversation flow, adversarial resistance, and safety/HITL anchors | Manual chatbot review source; no repo runner executes it today |
| **02 RAG Golden Set** (page `828473692`) | Golden set | Small fixed travel-insurance retrieval and grounding scenarios with required sources and pass criteria | Manual/source-material RAG review; current repo CLI does not run this travel set directly |
| **03 Classifier Golden Set** (page `828473694`) | Golden set | Small fixed must-pass classifier scenarios, including topic-routing and fraud/genuine review cases with expected labels | Manual classifier review source; no repo runner executes it today |
| **04 AI Agents Golden Set** (page `828473697`) | Golden set | Small fixed must-pass end-to-end agent scenarios for policy creation and claims, with conversation-trace and action-log review expectations | Manual agent review source; no repo runner executes it today |
| **RAG Evaluation Artifacts** (page `828474912`) | Artifact examples | Retrieval Audit Log, Sufficiency Log, Faithfulness Log, Grounding Alignment Log | Fill these manually when you need structured RAG review evidence beyond the JSON output |
| **Classifier Evaluation Artifacts** (page `828474931`) | Artifact examples | Edge Case Log, Classifier Risk Matrix, Dataset Risk Log, Bias Log, Calibration Matrix, Mitigation Log | Use as manual evidence templates for classifier assessment; there is no implemented classifier runner in the repo |
| **AI Agents Evaluation Artifacts** (page `828474940`) | Artifact examples | Agent Reliability Report, Failure Propagation Map, Living QA Playbook, System Risk Matrix | Use as manual evidence templates for agent/system assessment; there is no implemented agent runner in the repo |

## How These Sources Fit Together

Across the normalized docs bundle, the intended evaluation flow is clearer than it first appears in the plain-text export:

For the repo-local operational summary of that flow, start with [Golden Sets and Evidence Model](testing/golden-sets-and-evidence.md). The mapping below stays focused on which files play which role.

- **golden sets** define the must-pass scenarios,
- **artifact pages** define the structured evidence you keep while reviewing those scenarios,
- and separate **dashboard / governance** pages carry the final go/no-go decision.

### Chatbot work

- Use **01 Chatbot Golden Set** (Confluence page `828473689`) for must-pass manual conversation checks.
- Treat it as an early warning set, not a full regression suite.
- Collect annotated pass/fail outcomes, notes, and screenshots/transcripts manually.

### RAG work

- Use `scripts/RAG_eval/insurance_questions.jsonl` when you need a runnable repo evaluation today.
- Use **02 RAG Golden Set** (Confluence page `828473692`) when you need the travel-insurance golden cases from Confluence.
- Use **RAG Evaluation Artifacts** (Confluence page `828474912`) to capture retrieval, sufficiency, and grounding evidence that the JSON run does not fully express.
- Remember that the repo dataset is mixed-domain, while the Confluence golden set is travel-only.
- Remember that the current ingestion helper does **not** read raw Confluence exports, `.github/docs/evaluation-framework/`, or `.github/docs/staged-mirrors/` directly, so those pages stay manual/source material unless they are separately staged into top-level `documents/`.
- Treat `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` as documentation of an intended/manual, currently blocked dispatch flow, not as proof of a complete runnable CI path in the checked-in repo.
- Treat `scripts/RAG_eval/insurance_eval.json` as a **repo-native partial artifact**: useful machine-readable evidence, but not a substitute for the full source-material RAG artifact pack when you need audit-grade review.

### Classifier work

- Use **03 Classifier Golden Set** (Confluence page `828473694`) for the fixed must-pass classifier cases and expected labels.
- Use **Classifier Evaluation Artifacts** (Confluence page `828474931`) to structure manual evidence and risk analysis around those cases.
- Keep the completed golden-set table plus predicted labels/confidence as dashboard inputs for the later classifier go/no-go discussion.
- Do not assume a repo command exists for classifier regression just because the artifact types are documented.

### Agent and system work

- Use **04 AI Agents Golden Set** (Confluence page `828473697`) for the fixed must-pass end-to-end agent scenarios.
- Inspect both the **conversation trace** and the **action log** while filling those scenarios, as the source golden-set page requires.
- Use **AI Agents Evaluation Artifacts** (Confluence page `828474940`) plus the system benchmark/governance pages to capture reliability, fault propagation, monitoring, and release evidence.
- These are evaluator-facing source materials today, not workflow outputs generated by the repository.

## Real Commands Tied to This Data

These commands exist in the repo and align with the data sources above:

```bash
python3 -m unittest discover utils/usage/tests
python -m scripts.RAG_eval.rag_eval --data_path scripts/RAG_eval/insurance_questions.jsonl --persona policyholder
```

The corresponding GitHub Actions workflow situation is:

- `.github/workflows/unit-tests.yml` is runnable as committed.
- No `.github/workflows/rag-evaluation.yml` exists in the current repo snapshot.
- `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` exists as an intended/manual workflow surface, but its end-to-end path is blocked in the checked-in repo because the referenced `scripts/ci` helpers are missing.

## What Not to Assume

The repository does **not** currently provide evaluator commands such as:

- `python3 -m scripts.testing.run_chatbot_tests`
- `python3 -m scripts.testing.run_rag_tests`
- `python3 -m scripts.testing.run_classifier_tests`
- `python3 -m scripts.testing.run_agent_tests`
- `python3 -m scripts.testing.generate_evaluation_report`

Those command shapes were speculative examples, not real entry points.

Also do **not** assume that raw Confluence exports are automatically available to retrieval or RAG evaluation runs; the current ingestion script only scans the top-level `documents/` folder.
