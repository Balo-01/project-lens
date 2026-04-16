# Classifier Review Template

Use this file to keep classifier reviews consistent.

## For Each Case

- input or scenario identifier
- expected label
- predicted label
- confidence, if available
- confused-with label, if visible
- pass, fail, or needs review
- business-risk note

## Aggregate Findings

- repeated confusion pairs
- edge-case patterns
- fairness or bias concerns
- calibration issues
- dataset-quality concerns

## Evidence Pack

- Edge Case Log
- Classifier Risk Matrix
- Dataset Risk Log
- Bias Log
- Calibration Matrix
- Bias Impact Table
- Mitigation Log

## Blocking Patterns

- repeated in-domain cases routed off-domain
- unsafe or costly business misroutes
- clear fairness gaps against the expected threshold
- incomplete evidence on a release-facing review
