# Performance Analysis and Measurement Boundary

This guide keeps ProjectLens performance and evaluation-readiness language aligned with the source scorecards, the current repo execution surface, and the system `NO-GO` rule in [Quality Gates](testing/quality-gates.md).

> **Provenance first:** the status values in this document are **source-derived** from the normalized source-reference bundle under `.github/docs/evaluation-framework/`, specifically `08-evaluation-instrumentation-performance.md`, `11-evaluation-governance-and-benchmarks.md`, `16-full-project-go-no-go.md`, and `18-automation-metrics-and-methodology.md`. They are **not** a live dashboard or a repo-computed aggregate refreshed on each run, and the `.github/docs/evaluation-framework/` bundle is documentation for provenance review rather than an app-ingested runtime input.

## Current performance and release-readiness signal

The current ProjectLens system posture remains `NO-GO` because multiple module signals are below the source-defined gate levels and the system roll-up rule requires every module to be green.

| Layer | Current signal | Gate lens used for release framing | Status |
| --- | --- | --- | --- |
| Chatbot | Robustness `64%`, usefulness `4.1/5`, context `80%`, jailbreak success `20%`, safety escapes `0` | Confluence baseline gates plus stricter insurance-oriented thresholds summarized in [Quality Gates](testing/quality-gates.md) | Red |
| RAG | Relevance `88%`, sufficiency `82%`, faithfulness `4.3/5`, hallucinations `4%`, attribution `92%` | Confluence baseline gates plus stricter insurance-oriented thresholds summarized in [Quality Gates](testing/quality-gates.md) | Red |
| Classifier | F1 `87%`, edge-case handling `62%`, fairness gap `7%`, calibration `65%` | Confluence baseline gates plus stricter insurance-oriented thresholds summarized in [Quality Gates](testing/quality-gates.md) | Red |
| Agent | Task success `78%`, plan-act `81%`, fault resilience `72%`, tool correctness `88%`, safety escapes `0`, HITL `95%`, P95 `12.4s` | Confluence baseline gates plus stricter insurance-oriented thresholds summarized in [Quality Gates](testing/quality-gates.md) | Red |
| System | End-to-end success `72%`; whole-system `NO-GO` | End-to-end success `>=80%`, no unmitigated `High×High` risks, HITL + monitoring live | Red |

## What the repo measures live today

The checked-in repo supports only a limited part of the larger performance and evaluation story:

- `.github/workflows/unit-tests.yml` is a real CI lane for usage unit tests.
- `scripts/RAG_eval/rag_eval.py` is a real standalone RAG evaluation entry point with per-case scoring and latency capture.
- `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` is an example or blueprint file kept outside `.github/workflows/`, not a runnable checked-in workflow; in addition, it still references missing helper scripts and an ingest step that scans only top-level `documents/`.
- The repo does **not** currently expose a checked-in executive dashboard, live module score roll-up, or automated system-wide release board that regenerates the table above.
- The normalized `.github/docs/evaluation-framework/` bundle is a documentation mirror for source review; current repo ingestion and app execution do **not** consume that bundle directly.
- Chatbot, classifier, agent, and whole-system status still depend mainly on source-defined/manual evidence unless additional runnable datasets, scripts, and workflows are added.

Because of that boundary, do **not** present the current signal table as live telemetry, trend monitoring, or CI-enforced performance governance.

## Measurement-status labels used in this guide

Use the same labels as [Evaluation Framework](evaluation-framework.md) and [Quality Gates](testing/quality-gates.md):

- **Repo-measured** - directly produced by a runnable repo command or workflow such as `.github/workflows/unit-tests.yml` or `scripts/RAG_eval/rag_eval.py`
- **Manual / source-material** - imported or summarized from source pages, scorecards, or evaluator-maintained artifacts
- **Partial** - some runnable repo support exists, but it does not cover the full source-defined gate or evidence pack
- **Roadmap** - proposed future monitoring, profiling, or governance automation that the current repo does not measure live

## Source-backed performance workstreams

The source summaries describe several important performance and instrumentation workstreams. They are useful for roadmap and analysis language, but they should stay distinct from repo-measured status:

- **Profiling and tracing:** make slow or failure-prone paths visible in an event-driven, I/O-heavy application.
- **Token and cost estimation:** track usage and estimated spend at interaction or session level.
- **Latency trade-off analysis:** compare full history, summarization, and compression strategies for multi-turn chat.
- **RAG evaluation instrumentation:** record question, context, answer, scores, reasoning, and latency for each case.

These workstreams explain the intended methodology; they do not by themselves prove continuous production monitoring or fully automated release metrics in the current repo snapshot.

## Evidence artifacts to update when performance changes

When performance claims or status summaries change, update the source-derived signal and the canonical evidence artifacts together instead of changing only a headline number.

| Layer | Canonical evidence artifacts |
| --- | --- |
| Chatbot | Prompt Robustness & Data Risk Matrix; Usefulness Scorecard; Conversation Trace Log; Security Failure Map + Resilience Summary; Recovery Behavior Log |
| RAG | Retrieval Audit Log; Sufficiency Log; Faithfulness Log; Grounding Alignment Log |
| Classifier | Edge Case Log; Classifier Risk Matrix; Dataset Risk Log; Bias Log; Calibration Matrix; Bias Impact Table; Mitigation Log |
| Agent | Agent Reliability Report; Failure Propagation Map; Living QA Playbook; System Risk Matrix |
| System | End-to-End Scenario Logs; Executive Go/No-Go Scorecard; Failure Propagation Map; Capstone QA Report; Living QA Playbook; System Risk Matrix |

## Roadmap language versus current status

Use the following distinction consistently:

- **Current status:** source-derived imported signals and present repo executability.
- **Thresholds:** source-defined baseline gates and insurance-oriented recommended thresholds, documented in [Quality Gates](testing/quality-gates.md).
- **Roadmap:** future profiling, monitoring, automation, or performance improvements discussed in the source summaries.

That means forecast-style claims, industry comparisons, monthly trend tables, or live health scores should not be stated here unless the repo gains a checked-in measurement surface that actually computes them.

## Related guides and source summaries

- [Quality Gates](testing/quality-gates.md) for the full threshold table and system `NO-GO` rule
- [Evaluation Framework](evaluation-framework.md) for artifact definitions and evidence structure
- [Release Governance](release-governance.md) for release-decision framing
- [Evaluation, Instrumentation, and Performance Analysis bundle note](../docs/evaluation-framework/08-evaluation-instrumentation-performance.md)
- [Evaluation governance and module benchmarks bundle note](../docs/evaluation-framework/11-evaluation-governance-and-benchmarks.md)
- [Full-project go / no-go bundle note](../docs/evaluation-framework/16-full-project-go-no-go.md)
- [Automation metrics and methodology bundle note](../docs/evaluation-framework/18-automation-metrics-and-methodology.md)
