# System Decision Rule

Use this file when producing a system-level readiness view.

## Inputs

- module-level evidence or summaries
- system-level logs and risk artifacts
- threshold guidance from `.github/repo-guides/testing/quality-gates.md`

## Required Artifacts

- End-to-End Scenario Logs
- Failure Propagation Map
- System Risk Matrix
- Capstone QA Report
- Living QA Playbook
- Executive Go/No-Go Scorecard

## Decision Logic

- every module must be green
- no unmitigated HighxHigh risk may remain
- HITL readiness must be live
- monitoring readiness must be live

If any condition fails, the system remains `NO-GO`.

## Provenance Rule

- mark measured repo outputs as `repo-measured`
- mark Confluence-derived or manually reviewed artifacts as `manual/source-material`
- never collapse both into a single unlabeled score
