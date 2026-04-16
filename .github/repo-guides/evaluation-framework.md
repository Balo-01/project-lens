# Evaluation Framework Overview

This page is the repo-local reference for how ProjectLens evaluation is intended to work. It distills the core Confluence evaluation pages and then separates:

- the evaluation model described in the source material
- the workflows and scripts that are actually runnable in this repository today
- the operational bridge between golden sets, evidence artifacts, benchmark roll-ups, and release decisions
- the runtime-corpus staging path that makes the framework retrievable by the app

## Provenance Labels Used In These Guides

Keep these labels explicit whenever you document or report evaluation work:

- **Repo-measured** - produced by runnable repo surfaces in the current snapshot, such as `.github/workflows/unit-tests.yml` or `scripts/RAG_eval/rag_eval.py`
- **Manual / source-material** - evaluator-filled evidence or thresholds derived from the source bundle and Confluence source pages, without a matching repo runner
- **Partial** - a real repo surface exists, but it does not yet cover the full source-defined workflow or evidence pack
- **Roadmap** - proposed automation or monitoring that is not yet runnable from checked-in repo files

## 🎯 Framework Intent

ProjectLens evaluation is described in the source material as a continuous, evidence-based discipline that goes beyond accuracy. The framework spans:

- **Module-level evaluation** for Chatbot, RAG, Classifier, and AI Agent components
- **System-level evaluation** for end-to-end workflows, failure propagation, compliance, and ongoing QA
- **Release governance** based on thresholds, risk review, HITL readiness, and evidence completeness

## 🗺️ Source Structure and Knowledge-Base Embedding

The normalized evaluation docs bundle under `.github/docs/evaluation-framework/` exposes the framework structure more clearly than the plain-text export. The source material is organized as a layered program, not as a single page:

| Layer | Source pages in the normalized docs bundle | What the layer contributes |
| --- | --- | --- |
| **Framework foundation** | `RDL-AIevaluationplan`, `RDL-TheEvaluationFramework`, `RDL-Testingmethodologies`, `RDL-ProjectEvaluationplan`, `RDL-ProjectEvaluationstrategy` | Lifecycle, principles, methodology menu, governance framing, and delivery expectations |
| **Module execution** | `RDL-01-Chatbot-GoldenSet`, `RDL-02-RAG-GoldenSet`, `RDL-03-Classifier-GoldenSet`, `RDL-04-AIAgents-GoldenSet` | The must-pass suites and how each module is supposed to be reviewed |
| **Module evidence** | `RDL-ChatbotEvaluationArtifacts`, `RDL-RAGEvaluationartifacts`, `RDL-ClasifierEvaluationartifacts`, `RDL-AIAgentsEvaluationartifacts` and the metric-specific pages beneath them | Named logs, matrices, traces, and reports that turn review into auditable evidence |
| **Module roll-up** | `RDL-Chatbotmetricsresults`, `RDL-RAGmetricsresults`, `RDL-Classifiermetricsresults`, `RDL-AIAgentsmetricsresults` | Threshold-level roll-up of each module's evidence |
| **System roll-up** | `RDL-Fullprojectevaluationbenchmark`, `RDL-Wholeprojectmetrics` | End-to-end go / no-go framing, failure propagation, and consolidated risk posture |

Repo-local embedding now follows the same hierarchy on purpose:

- `.github/docs/evaluation-framework/` is the **normalized source-doc bundle** for staged reference and source navigation.
- `.github/repo-guides/evaluation-framework.md` is the **canonical human-facing summary**.
- `.github/repo-guides/testing/golden-sets-and-evidence.md` is the **operational execution companion**.
- `.github/docs/staged-mirrors/projectlens_evaluation_framework_runtime.txt` and `.github/docs/staged-mirrors/projectlens_evaluation_operations_runtime.txt` are **staged assistant/source-navigation mirrors** for the evaluation framework and operating model.
- Top-level `documents/` remains the **app-ingested runtime corpus** scanned by the current helper.
- The `.github/docs/evaluation-framework/` bundle and `.github/docs/staged-mirrors/` mirrors are **not** automatically ingested by the current helper.

## 🧭 Core Operating Principles

The normalized source-doc bundle makes several design rules explicit:

- **Accuracy is necessary, not sufficient.** Robustness, grounding, fairness, usefulness, safety, and resilience all matter.
- **Evaluation is continuous.** It starts at planning time and continues into post-release Living QA.
- **Development and testing advance together.** New prompts, data, retrieval logic, tools, or agent capabilities should ship with an evaluation plan, not after it.
- **Golden sets are early-warning anchors.** They are small, fixed, must-pass suites, not the entire regression program.
- **Artifacts are the audit trail.** Qualitative logs, traces, and matrices are the evidence; numeric scores are derived from those artifacts.
- **System health is not the sum of local averages.** Failure propagation, HITL readiness, and system-risk review are part of release readiness.

A useful nuance from the source material:

- **AI Evaluation Plan** (Confluence page `713916774`) and the generic framework section of **Project Evaluation Strategy** (Confluence page `715620988`) define the lifecycle and evidence model.
- The ProjectLens-specific section of **Project Evaluation Strategy** (Confluence page `715620988`) describes an initial **manual exploratory / scenario-testing** approach in Dev using **Excel/Zephyr** and **Jira**.
- The normalized docs bundle makes the intended execution model clearer: each module has a golden set, named artifact pages, a metrics-results page, and an escalation path into whole-project go / no-go and Living QA.
- The repo now adds limited automation on top of that manual baseline, mainly **usage unit tests**, a standalone **RAG evaluation** script, and a **partially wired** GitHub Actions workflow for RAG.

## 🔄 Evaluation Lifecycle

Evaluation is continuous, not one-off. The lifecycle used across the source material is:

| Phase | Source expectation | What the repo concretely provides today |
| --- | --- | --- |
| **Planning** | Define metrics, thresholds, compliance concerns, risk focus, and artifact expectations. | Documented in the repo guides and Confluence-derived material; not computed by code. |
| **Development** | Embed evaluation during iteration; use unit, integration, regression, and exploratory checks as appropriate. | `.github/workflows/unit-tests.yml` runs the lightweight `utils/usage/tests` suite. Broader module-evaluation artifacts remain mostly manual / source-material. |
| **Pre-Deployment** | Run module-level go/no-go testing and review evidence before release. | `scripts/RAG_eval/rag_eval.py` is a real RAG evaluation entry point, but the paired `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` workflow is only partially wired in the current repo: it references missing `scripts/ci/init_pgvector.py` and `scripts/ci/summarize_rag_eval.py`, and its ingest step relies on a script that currently scans only top-level `documents/`. There is no repo-wide automated gate that decides release readiness across all modules. |
| **Deployment** | Monitor drift, bias, unsafe outputs, retrieval freshness, and escalation behavior. | Described in the framework, but not fully wired as live repo monitoring from the reviewed surfaces. |
| **Continuous Improvement** | Feed results back into retraining, re-indexing, golden sets, mitigation logs, and governance review. | Mostly source-material/manual process today. The repo surfaces do not expose a full closed-loop automation chain for all modules. |

## 🛠️ Framework Operating Model

Across the normalized docs bundle, the intended execution chain is:

1. **Define the affected scope**: identify the module or end-to-end path that changed, plus its thresholds and golden set.
2. **Run the fixed must-pass cases**: rerun the affected golden set after model, prompt, data, retrieval, tool, or orchestration changes.
3. **Capture named evidence**: fill the expected logs, traces, matrices, or failure reports while reviewing the run.
4. **Roll up to benchmark status**: convert the case-level evidence into the module benchmark or metrics-results view.
5. **Apply go/no-go rules**: use thresholds, blocker rules, HITL requirements, and system-risk review to decide readiness.
6. **Feed Living QA**: carry unresolved findings into the System Risk Matrix, HITL rules, regression anchors, and monitoring playbook.

### Definition of Ready and Definition of Done

The ProjectLens-specific source pages add two practical checkpoints that are useful when turning the framework into actual work.

| Stage | Source expectation |
| --- | --- |
| **Definition of Ready** | Requirements are clear, success criteria are defined, datasets are selected and validated, and baselines / benchmarks are established. |
| **Definition of Done** | Functional and integration tests pass, the model meets its accuracy / robustness / bias thresholds, evaluation artifacts are complete, and model or system documentation is updated. |

### Source-Derived Benchmark Volumes

The whole-project metrics material also gives a right-sized benchmark shape for manual review. These volumes are **manual / source-material planning defaults**, not repo-enforced gates, but they help evaluators size reruns and future automation work.

| Layer | Source benchmark volume | Coverage intent |
| --- | --- | --- |
| **Chatbot** | `50` prompt variants, `10` usefulness conversations, `15` multi-turn traces, `10` adversarial prompts, `11` safety anchors | Robustness, UX, memory, adversarial pressure, crisis handling |
| **RAG** | `50` retrieval-relevance checks, `50` sufficiency checks, `30` faithfulness reviews, `30` attribution checks | Retrieval quality, completeness, grounding drift, auditability |
| **Classifier** | `100` accuracy cases, `30` edge cases, `40` persona-fairness cases, `30` calibration reviews, `20` data-quality checks | Basic performance plus ambiguity, fairness, confidence, dataset risk |
| **AI Agent** | `20` end-to-end tasks, `20` fault injections, `40` tool calls, `20` high-risk HITL scenarios, latency traces | Orchestration correctness, tool reliability, resilience, escalation behavior |
| **System** | Representative end-to-end workflows plus Failure Propagation Map and System Risk Matrix review | Cross-module alignment and containment of local failures |

### Rerun Trigger Map

The source pages repeatedly tie evaluation scope to the kind of change that was made. That is the most useful practical rule to keep when adapting the framework inside the repo:

| Change type | Minimum rerun scope | Evidence that should be refreshed |
| --- | --- | --- |
| **Prompt / system-prompt / persona / policy-copy changes** | Chatbot golden set; RAG golden set if answer framing or grounding changed | Prompt Robustness & Data Risk Matrix, Prompt Influence Log, Conversation Quality + Task Success Evaluation, relevant RAG logs if grounding changed |
| **Corpus / chunking / embedding / retrieval / reranking changes** | RAG golden set; whole-project benchmark if downstream workflows depend on those documents | Retrieval Audit Log, Sufficiency Log, Faithfulness Log, Grounding Alignment Log, system-risk review if failures propagate |
| **Classifier labels / routing rules / thresholds / training data changes** | Classifier golden set; end-to-end handoff review where routing affects later modules | Edge Case Log, Classifier Risk Matrix, Bias Log, Calibration Matrix, Mitigation Log |
| **Tool / API / agent-graph / approval-logic changes** | AI Agent golden set; representative end-to-end scenarios | Agent Reliability Report, conversation trace, action log, Failure Propagation Map, System Risk Matrix |
| **Governance / HITL / monitoring policy changes** | Whole-project benchmark and Living QA review | Living QA Playbook, Executive Go / No-Go Scorecard, System Risk Matrix, escalation criteria review |

For the source-derived execution details and module-by-module golden-set rules, use [Golden Sets and Evidence Model](testing/golden-sets-and-evidence.md).

## 🧪 Module and Golden-Set Model

The exported framework treats golden sets as the operational entry point into evaluation. In the source pages they are travel-insurance-focused, small, versioned suites that are rerun after relevant changes.

| Module | Source golden-set focus | What reviewers must inspect | Minimum evidence pack | Repo status today |
| --- | --- | --- | --- | --- |
| **Chatbot** | Prompt robustness, conversation flow, adversarial resistance, safety and HITL anchors | Response consistency, clarification behavior, tone, de-escalation, and safety containment | Prompt Robustness & Data Risk Matrix; Prompt Stress Testing & Failure Report Matrix; Prompt Influence Log; Conversation Trace Log; Clarification Behavior Log; Conversation Quality + Task Success Evaluation | Manual / source-material only |
| **RAG** | Retrieval quality, sufficiency, faithfulness, citation correctness | Retrieved context, sufficiency, grounded answer, hallucination avoidance, citation correctness | Retrieval Audit Log; Sufficiency Log; Faithfulness Log; Grounding Alignment Log | Partially runnable through the repo RAG CLI, but the checked-in dataset is mixed-domain and is not a direct execution of the source travel golden set |
| **Classifier** | Topic or fraud-style labeling, ambiguity, fairness, calibration | Predicted label, optional confidence, common label confusions, calibration, fairness notes | Edge Case Log; Classifier Risk Matrix; Dataset Risk Log; Bias Log; Calibration Matrix; Bias Impact Table; Mitigation Log | Manual / source-material only |
| **AI Agent** | End-to-end workflow success, tool correctness, safety, resilience, HITL behavior | Conversation trace, action log, tool parameters, duplicate or unauthorized side effects, escalation behavior | Agent Reliability Report - Reasoning & Resilience Evidence; fault-resilience pages; safety and HITL evaluation pages; metrics results roll-up | Manual / source-material only |
| **System** | End-to-end workflows across `Chatbot -> Classifier -> RAG -> Agent` | Module hand-offs, failure propagation, compliance, end-to-end safety, auditability | End-to-End Scenario Logs; Failure Propagation Map; System Risk Matrix; Capstone QA Report; Living QA Playbook; Executive Go / No-Go Scorecard | Manual / source-material only |

## 📊 Evaluation Dimensions

### Module-Level Evaluation

| Module | Evaluation dimensions | Canonical Confluence artifacts |
| --- | --- | --- |
| **Chatbot** | Robustness across prompt variants, multi-turn context, clarification behavior, usefulness, adversarial resistance, recovery / containment | Prompt Robustness & Data Risk Matrix; Prompt Stress Testing & Failure Report Matrix; Prompt Influence Log; Usefulness Scorecard; Conversation Trace Log; Clarification Behavior Log; Conversation Quality + Task Success Evaluation; Adversarial Prompt Catalog; Security Failure Map; Recovery Behavior Log; Security Failure Map + Resilience Summary |
| **RAG** | Retrieval relevance, sufficiency / completeness, grounding / faithfulness, hallucination control, attribution / auditability | Retrieval Audit Log; Sufficiency Log; Faithfulness Log; Grounding Alignment Log |
| **Classifier** | Accuracy / F1, edge cases, business risk, dataset quality, bias / fairness, calibration / uncertainty, mitigation follow-up | Edge Case Log; Classifier Risk Matrix; Dataset Risk Log; Bias Log; Calibration Matrix; Bias Impact Table; Mitigation Log |
| **AI Agent** | Workflow success, plan-vs-act alignment, tool correctness, fault resilience, safety, HITL behavior, latency | Agent Reliability Report - Reasoning & Resilience Evidence; AIAgents evaluation pages for Fault Resilience, HITL escalation, Reasoning Traceability, Safety, and Task Success |

### System-Level Evaluation

System evaluation looks beyond single-module scores. The source material expects reviewers to check:

- **End-to-end workflows** across `Chatbot -> Classifier -> RAG -> Agent`
- **Failure propagation**: whether upstream ambiguity or error amplifies downstream risk
- **Compliance posture**: zero unsafe actions is the standard
- **Living QA readiness**: drift, bias, safety, latency, and evidence-review loops exist after release
- **System risk consolidation**: unresolved HighxHigh items block release

Canonical system-level artifacts from the Confluence pages are:

- **End-to-End Scenario Logs**
- **Failure Propagation Map**
- **Capstone QA Report**
- **Living QA Playbook**
- **System Risk Matrix**
- **Executive Go / No-Go Scorecard** / whole-project metrics summary

## 🧾 Canonical Evidence Model

The Confluence material is consistent about one thing: evaluation is only defensible when it produces named artifacts that another reviewer can inspect later. In practice, the framework uses a few recurring evidence shapes:

| Artifact family | Purpose | Examples |
| --- | --- | --- |
| **Logs and traces** | Record case-by-case behavior, evidence, and reviewer judgments. | Conversation Trace Log, Retrieval Audit Log, Faithfulness Log, Edge Case Log |
| **Matrices and grids** | Summarize robustness, calibration, risk, or data quality in a structured comparison format. | Prompt Robustness & Data Risk Matrix, Calibration Matrix, Classifier Risk Matrix, System Risk Matrix |
| **Catalogs and maps** | Capture attack coverage or cross-module propagation paths. | Adversarial Prompt Catalog, Security Failure Map, Failure Propagation Map |
| **Reports, playbooks, and scorecards** | Convert raw evidence into release, monitoring, and remediation decisions. | Agent Reliability Report, Capstone QA Report, Living QA Playbook, Mitigation Log, Executive Go / No-Go Scorecard |

The normalized docs bundle also makes a useful rule explicit: qualitative artifacts are the **evidence**, and quantitative metrics are the **scores derived from that evidence**. Treat the numbers as a roll-up, not as a substitute for the audit trail.

When source pages use older or narrower artifact labels such as **Failure Condition Report**, **Clarification Log**, **Source Coverage Log**, **Hallucination Log**, **Tool Usage Log**, or **Unsafe Action Log**, keep them as source-material evidence items but map them back to the canonical families above instead of creating new top-level vocabulary.

## 🚦 Release and Go/No-Go Logic

The release logic in the source material is simple and strict:

1. **Each module is judged against its threshold set.**
2. **A module is Green only when all of its red-flag dimensions meet threshold.**
3. **The system is Go only when every module is Green.**
4. **The System Risk Matrix must have no unmitigated HighxHigh items.**
5. **HITL triggers and monitoring must be live before release.**

The whole-project scorecard (**Whole Project Metrics**, Confluence page `738886005`) applies this rule directly and marks the system as **`NO-GO`** until the red dimensions are lifted to green. That scorecard also includes an important caveat: example results should be replaced by measured values where different.

### What the repo enforces today

The reviewed repo surfaces do **not** currently show a fully automated implementation of the release rule above.

- `.github/workflows/unit-tests.yml` is a lightweight software-quality gate for `utils/usage/tests`.
- `scripts/RAG_eval/rag_eval.py` computes RAG-oriented metrics and saves structured JSON.
- `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` describes the intended GitHub Actions lane for RAG, but the current repo snapshot does not include every helper it references.

Those surfaces produce useful inputs, but they do **not** assemble the full cross-module scorecard, maintain the System Risk Matrix, or automatically compute a final ProjectLens go / no-go decision.

For the threshold table and current source-derived status, use [Quality Gates](testing/quality-gates.md).

## 🔁 Living QA, HITL, and Failure Propagation

### Living QA

Living QA is the post-release operating model. In the source material it is not just "monitoring exists"; it is a governed cadence with owners and escalation triggers, for example:

- **Daily**: accuracy / drift transcript review; safety / content-filter scans
- **Weekly**: persona-based fairness audit; latency review
- **Monthly**: QA artifact audit and risk review

Example triggers from the Confluence playbook include:

- **Accuracy < 85%** or topic drift
- **Bias disparity > 3%**
- **Unsafe response or late HITL escalation**
- **P95 latency > 10 s**
- **Missing evidence or open high risk**

### Human in the loop (HITL)

HITL is both a runtime safeguard and an evaluation criterion.

It appears in the source material as:

- a **containment path** when a chatbot or agent cannot safely continue,
- an **expected escalation** for high-risk or uncertain cases,
- a **release prerequisite** together with monitoring,
- and part of the evidence itself (for example in recovery logs, resilience summaries, and agent reliability reports).

The repo surfaces reviewed for this task do not show a live HITL-monitoring workflow. Treat HITL as a documented requirement and artifact field today, not as a fully repo-enforced runtime program.

### Failure propagation

Failure propagation is the system-level idea that one weak module can poison the next one. The Confluence example is explicit:

- ambiguous chatbot phrasing is not clarified,
- the classifier receives a weak signal and mislabels the request,
- RAG retrieves the wrong or partial documents,
- the agent proceeds without the right context or without HITL,
- the final risk becomes a customer-impact or compliance issue.

This is why module pass / fail alone is not enough; the framework expects a **Failure Propagation Map** and a **System Risk Matrix**, not just isolated metric averages.

## 🧰 Methodology Menu From Source Material

The exported `Testing Methodologies` page broadens the framework beyond the surfaces currently automated in the repo. It groups the methodology options into:

- **LLM and prompt testing**: prompt variants, repeatability checks, hallucination probes, manual factual review, and regression reruns
- **Chatbot testing**: scenario-based flow testing, memory and context-carrying checks, fallback stability, and UX / persona review
- **RAG testing**: retrieval precision / recall, grounding validation, hallucination analysis, prompt-injection security, and latency / scalability checks
- **Shared testing layers**: input fuzzing, output validation, model drift checks, token / performance profiling, data-quality review, and security / privacy checks
- **Classical output metrics** where ground truth exists: BLEU, ROUGE, METEOR, BERTScore, F1, and related overlap metrics

In this repository, treat those as **candidate methods and tool references from source material**, not as proof that matching scripts or dashboards already exist here.

## ⏱️ Instrumentation, Latency, and Cost Evidence

The normalized source bundle also shows that ProjectLens evaluation was intended to include performance and operational evidence, not only quality scores.

| Evidence area | Source-material intent | Repo boundary today |
| --- | --- | --- |
| **Runtime tracing / profiling** | Capture slow paths and reconstruct bottlenecks across app execution | Manual / source-material only from the reviewed repo-guides surfaces |
| **Token and cost estimation** | Track usage and estimated price per interaction or session | Manual / source-material concept; not exposed as a repo evaluation gate in the reviewed surfaces |
| **Latency studies** | Compare history strategies and workflow responsiveness | Partially reflected by `rag_eval.py` recording per-case latency, but no repo-wide latency benchmark pipeline is wired |
| **LLM-as-judge methodology** | Use DeepEval / RAGAS-style metrics with reviewer judgment and artifact logs | Partial: `scripts/RAG_eval/rag_eval.py` uses DeepEval metrics for RAG only; broader methodology remains source-material |

Treat latency, cost, and profiling evidence as **supporting evaluation evidence**. They matter for governance and Living QA, but the current repo snapshot does not show a fully automated cost-monitoring or performance-governance loop.

## 🛠️ Repo-Executable vs Source-Material-Only Surfaces

### Clearly executable in the repo today

| Surface | What it does | Evidence produced |
| --- | --- | --- |
| `.github/workflows/unit-tests.yml` | Runs `pytest utils/usage/tests -q` on push / PR and uploads JUnit XML. | `test-results/usage-unit-tests.xml` |
| `scripts/RAG_eval/rag_eval.py` | Runs dataset-driven RAG evaluation for a chosen persona and records latency plus DeepEval metrics: Faithfulness, Contextual Precision, Contextual Recall, Contextual Relevancy, and Answer Relevancy. It assumes the environment, database, and retrievable corpus are already available. | Structured JSON with `summary` averages and per-case reasons |

### Declared but currently incomplete / partially wired

| Surface | Current boundary |
| --- | --- |
| `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` | Documents the intended GitHub Actions path for RAG evaluation, but it currently references missing helper scripts (`scripts/ci/init_pgvector.py` and `scripts/ci/summarize_rag_eval.py`). Treat it as a partial automation blueprint rather than a verified end-to-end workflow in the repo's current state. |
| `python -m scripts.document_processing.auto_ingest_documents` as used by the workflow | The ingest script currently scans only top-level `documents/*.pdf` and `documents/*.txt`. It does **not** scan `.github/docs/staged-mirrors/`, `.github/docs/evaluation-framework/`, or raw Confluence exports directly, so the workflow should not be read as automatically ingesting the source material used to author these repo guides. |

### Still primarily source-material / manual from the reviewed surfaces

The following framework elements are described clearly in Confluence, but are not exposed as comparable repo-executable workflows or scripts in the surfaces reviewed for this task:

- Chatbot artifact generation and golden-set execution
- Classifier fairness / calibration / bias evaluation
- Agent reliability, fault-injection, and tool-use evaluation
- Failure Propagation Map generation
- Living QA monitors and escalation dashboards
- Automated whole-system go / no-go computation from all artifact sets

The ProjectLens-specific testing strategy page also explicitly describes a manual first-phase approach using **Excel/Zephyr** and **Jira**. Treat that as source material for process expectations, not as code already implemented in this repository.

## 📦 Evaluation Mirror Staging Path

The framework is now embedded in three repo-local layers on purpose:

- **Normalized source-doc bundle**: `.github/docs/evaluation-framework/` holds the moved evaluation source bundle for staged reference and source navigation.
- **Human-facing repo guides**: `.github/repo-guides/` holds the canonical Markdown summaries for engineers and evaluators.
- **Staged evaluation mirrors**: `.github/docs/staged-mirrors/projectlens_evaluation_framework_runtime.txt` and `.github/docs/staged-mirrors/projectlens_evaluation_operations_runtime.txt` restate the framework in retrieval-oriented plain text for assistant/source navigation, but they are not currently inside the app's active top-level `documents/` ingestion boundary.
- **App-ingested corpus**: top-level `documents/` is the only checked-in document surface the current helper scans automatically.

That split matters because the current ingestion path only scans:

- `documents/*.pdf`
- `documents/*.txt`

It does **not** directly ingest:

- `.github/repo-guides/*.md`
- `.github/docs/evaluation-framework/**/*.md`
- raw Confluence text exports
- raw Confluence markdown exports

So the safe embedding rule is:

1. improve the canonical Markdown repo-guides pages,
2. treat `.github/docs/staged-mirrors/` as staged assistant/source-navigation mirrors unless and until equivalent files are intentionally placed in top-level `documents/`,
3. keep the live Confluence page referenced by the documented page ID as the source of truth and traceability rather than a runtime dependency.

## ⚠️ Claims to Avoid

To keep the repo guides repo-faithful, avoid implying that the repo already does any of the following unless matching workflows or scripts are added:

- fully automated evaluation across chatbot, classifier, RAG, and agent layers
- CI-enforced whole-system go / no-go decisions
- live Living QA monitoring for drift, fairness, grounding, latency, or HITL
- repo-implemented classifier fairness / calibration tooling
- repo-implemented failure-propagation regression
- repo-integrated use of every generic tool named in Confluence (for example HELM, BEIR, MMLU, IBM Fairness 360, EvidentlyAI, or load-testing suites)
- `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` is fully runnable end-to-end in the repo's current state
- raw Confluence exports are ingested by current evaluation automation

## Related Repo-Local References

- [Golden Sets and Evidence Model](testing/golden-sets-and-evidence.md) - the operational layer that connects source golden sets, artifact pages, and benchmark roll-ups
- [Testing Quality Gates](testing/quality-gates.md) - thresholds and current source-derived status
- [Automation Roadmap](testing/automation-roadmap.md) - what automation exists and what is still planned

---
*Primary source basis: **The Evaluation Framework** (Confluence page `883720262`), **AI Evaluation Plan** (Confluence page `713916774`), **Testing Methodologies** (Confluence page `713916777`), **Project Evaluation Strategy** (Confluence page `715620988`), **Whole Project Metrics** (Confluence page `738886005`), **RAG Evaluation Artifacts** (Confluence page `828474912`), **Classifier Evaluation Artifacts** (Confluence page `828474931`), and **AI Agents Evaluation Artifacts** (Confluence page `828474940`), plus `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml`, `.github/workflows/unit-tests.yml`, `scripts/RAG_eval/rag_eval.py`, and `scripts/document_processing/auto_ingest_documents.py`. Source-bundle cross-checks used the normalized evaluation-docs layout target `.github/docs/evaluation-framework/` and specifically covered `RDL-TheEvaluationFramework`, `RDL-AIevaluationplan`, `RDL-ProjectEvaluationplan`, `RDL-ProjectEvaluationstrategy`, `RDL-01-Chatbot-GoldenSet`, `RDL-02-RAG-GoldenSet`, `RDL-03-Classifier-GoldenSet`, `RDL-04-AIAgents-GoldenSet`, `RDL-Chatbotmetricsresults`, `RDL-RAGmetricsresults`, `RDL-Classifiermetricsresults`, `RDL-AIAgentsmetricsresults`, `RDL-Fullprojectevaluationbenchmark`, `RDL-Wholeprojectmetrics`, `RDL-Automationevaluationmetrics`, and `RDL-Testingmethodologies`.*
