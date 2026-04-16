---
name: projectlens-system-evaluator
description: "Roll up ProjectLens module evidence into system-level readiness and risk posture. Use when reviewing whole-project benchmarks, end-to-end scenarios, failure propagation, living QA, release readiness, system risk, or executive go or no-go decisions."
---

# ProjectLens System Evaluator

Use this skill for system-level evaluation and release framing. Build on module-level evidence instead of inventing a single automated score for the whole system.

## Quick Start

1. Read `projectlens-eval-core` first.
2. Gather the outputs or evidence packs from the module skills.
3. Read `.github/repo-guides/testing/quality-gates.md`.
4. Load [references/system-decision-rule.md](references/system-decision-rule.md).
5. Separate `repo-measured` signals from `manual/source-material` inputs before synthesizing a system view.

## Build The System View

Inspect:

- module handoffs
- end-to-end success paths
- failure propagation paths
- compliance and safety posture
- HITL and monitoring readiness
- unresolved high-severity and high-likelihood risks

## Collect The Evidence

Always structure the review around:

- End-to-End Scenario Logs
- Failure Propagation Map
- System Risk Matrix
- Capstone QA Report
- Living QA Playbook
- Executive Go/No-Go Scorecard

## Apply The Decision Rule

- every module must be green
- unresolved HighxHigh risk keeps the system in `NO-GO`
- missing HITL or monitoring readiness keeps the system in `NO-GO`
- do not present source-derived example scores as freshly measured repo output

## Return The Result

Always return:

1. module status summary with provenance labels
2. end-to-end blockers
3. failure-propagation summary
4. system-risk summary
5. go or no-go recommendation
6. evidence still missing before a credible release decision

## Reference Map

- [references/system-decision-rule.md](references/system-decision-rule.md): system roll-up and blocker rules
