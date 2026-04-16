---
name: projectlens-classifier-evaluator
description: "Evaluate ProjectLens classifier behavior using the repository's manual and source-defined evidence model. Use when reviewing label accuracy, F1, edge cases, fairness, calibration, dataset risk, topic-routing changes, fraud or genuine review patterns, or classifier rerun scope after label, routing, threshold, or training-data changes."
---

# ProjectLens Classifier Evaluator

Use this skill for classifier-focused evaluation work. Treat classifier evaluation as manual or source-material unless a repo-native classifier runner is added later.

## Quick Start

1. Read `projectlens-eval-core` first.
2. Read `.github/repo-guides/testing/golden-sets-and-evidence.md` and `.github/repo-guides/testing/quality-gates.md`.
3. Load [references/classifier-review-template.md](references/classifier-review-template.md).
4. State explicitly that the repo does not provide a standard classifier regression command today.
5. Structure the work around the named evidence artifacts and blocker patterns.

## Review Focus

- predicted label correctness
- confidence, if available
- repeated confusion pairs
- edge-case handling
- calibration behavior
- fairness and business-risking misroutes
- dataset risks that explain persistent failure patterns

## Collect The Evidence

Always structure the review around:

- Edge Case Log
- Classifier Risk Matrix
- Dataset Risk Log
- Bias Log
- Calibration Matrix
- Bias Impact Table
- Mitigation Log

## Apply Blocking Logic

- Repeated clear in-domain cases routed off-domain are blocking.
- Repeated unsafe business misroutes are blocking.
- Do not hide fairness or calibration failures behind average accuracy.
- Do not mark the classifier green if the evidence pack is incomplete.

## Return The Result

Always return:

1. the scenario set reviewed
2. the main confusion or risk patterns
3. the evidence artifacts completed
4. the missing evidence
5. the blocker status
6. whether the signal is repo-measured or manual/source-material

## Reference Map

- [references/classifier-review-template.md](references/classifier-review-template.md): manual case-review checklist and reporting shape
