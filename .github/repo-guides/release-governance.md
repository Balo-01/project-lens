# Release Governance

This guide defines the ProjectLens release-decision model in source-accurate terms and keeps it aligned with [Quality Gates](testing/quality-gates.md), [Evaluation Framework](evaluation-framework.md), and the normalized source-reference bundle under `.github/docs/evaluation-framework/`.

> **Governance provenance:** ProjectLens release governance is currently an **evidence-driven manual roll-up**, not a repo-computed release board. The threshold logic and blocker language below are distilled from `.github/docs/evaluation-framework/11-evaluation-governance-and-benchmarks.md`, `16-full-project-go-no-go.md`, `19-evaluation-strategy-and-plans.md`, and `33-evaluation-framework-standalone.md`. That bundle is a documentation mirror for provenance review, not an app-ingested or repo-executed release-control surface.

## Governance posture

The source material treats release governance as the layer that rolls module evidence into a system decision. Its purpose is to answer a narrow question:

**Is the end-to-end ProjectLens workflow safe, compliant, auditable, and monitorable enough to release?**

That governance posture depends on preserved artifacts and manual review, not only on isolated module scores.

## Source-derived release decision rules

The release rule is intentionally strict:

- every module must be green,
- system-level end-to-end success must meet threshold,
- unresolved `High×High` system risks block release,
- compliance errors must remain `0`,
- and HITL plus monitoring must be live.

The source benchmark pages also preserve these explicit `NO-GO` conditions:

- a single-point failure propagates across more than `2` modules,
- critical end-to-end flows break repeatedly,
- fabricated policies, terms, regulations, or other unsafe system behavior appear,
- high-severity frequent system risks remain unresolved,
- or monitoring and HITL are missing or inconsistent across modules.

If any module remains Yellow or Red, the system stays `NO-GO`.

## Signal labels for release evidence

Use the same labels as [Evaluation Framework](evaluation-framework.md) and [Quality Gates](testing/quality-gates.md):

- **Repo-measured** - directly produced by a runnable repo command or workflow
- **Manual / source-material** - imported or reviewer-maintained evidence from source pages, scorecards, and artifact packs
- **Partial** - some runnable repo support exists, but it does not implement the full source-defined gate
- **Roadmap** - future governance or monitoring automation that is not yet runnable from checked-in repo files

## Current release posture

The current repo guide posture remains **`NO-GO`**, based on the imported source signals summarized in [Quality Gates](testing/quality-gates.md) and [Performance Analysis](performance-analysis.md):

- Chatbot robustness, context handling, and jailbreak resistance are below the source gate levels.
- RAG relevance, sufficiency, faithfulness, and attribution remain below the source gate levels.
- Classifier F1, fairness gap, edge-case handling, and calibration remain below the source gate levels.
- Agent task success, plan-act alignment, fault resilience, HITL, and P95 latency remain below the source gate levels.
- System end-to-end success is `72%`, below the `>=80%` release threshold.

These values are **source-derived current signals**, not freshly recomputed repo output.

## Evidence required for a defensible release decision

Release governance depends on the canonical artifacts below. When a module changes status, update the corresponding artifact references and the roll-up summary together.

| Layer | Canonical evidence artifacts |
| --- | --- |
| Chatbot | Prompt Robustness & Data Risk Matrix; Usefulness Scorecard; Conversation Trace Log; Security Failure Map + Resilience Summary; Recovery Behavior Log |
| RAG | Retrieval Audit Log; Sufficiency Log; Faithfulness Log; Grounding Alignment Log |
| Classifier | Edge Case Log; Classifier Risk Matrix; Dataset Risk Log; Bias Log; Calibration Matrix; Bias Impact Table; Mitigation Log |
| Agent | Agent Reliability Report; Failure Propagation Map; Living QA Playbook; System Risk Matrix |
| System | End-to-End Scenario Logs; Executive Go/No-Go Scorecard; Failure Propagation Map; Capstone QA Report; Living QA Playbook; System Risk Matrix |

## Living QA expectations

The source governance model does not stop at pre-release testing. A release-ready system is also expected to support:

- ongoing monitoring,
- drift review,
- escalation ownership,
- HITL readiness,
- and continued evidence collection after deployment.

That is a governance expectation, not proof that the current repo already automates all of those activities.

## Repo automation boundary

The checked-in repo contains only limited executable governance-related surfaces:

- `.github/workflows/unit-tests.yml` provides a real CI lane for usage unit tests.
- `scripts/RAG_eval/rag_eval.py` provides a real standalone RAG evaluation path.
- `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` is an example or blueprint kept outside `.github/workflows/`, not a runnable checked-in release workflow; it also remains partial because it references missing helper scripts and a limited top-level `documents/` ingest step.

The repo does **not** currently prove:

- an automated release board,
- a live executive quality dashboard,
- a checked-in system-wide benchmark pipeline for chatbot, classifier, agent, and whole-project gates,
- or production monitoring that automatically flips the release decision.

The normalized `.github/docs/evaluation-framework/` bundle also does **not** change that boundary: it is documentation for provenance review, not a live runtime or ingestion input.

So release language in this guide should remain evidence-based and explicit about what is imported versus what the repo measures live.

## How this guide should be used

Use this file to frame release decisions and blocker logic. Use the linked docs below for the underlying detail:

- [Quality Gates](testing/quality-gates.md) for thresholds, current signal values, and the system gate summary
- [Performance Analysis](performance-analysis.md) for measurement boundary and performance-status framing
- [Evaluation Framework](evaluation-framework.md) for artifact definitions and evidence structure
- [Development Process](development-process.md) for day-to-day workflow ownership and delivery expectations

## Source bundle notes reviewed

- [Evaluation governance and module benchmarks](../docs/evaluation-framework/11-evaluation-governance-and-benchmarks.md)
- [Full-project go / no-go](../docs/evaluation-framework/16-full-project-go-no-go.md)
- [Automation metrics and methodology](../docs/evaluation-framework/18-automation-metrics-and-methodology.md)
- [Evaluation strategy and plans](../docs/evaluation-framework/19-evaluation-strategy-and-plans.md)
- [The Evaluation Framework](../docs/evaluation-framework/33-evaluation-framework-standalone.md)
