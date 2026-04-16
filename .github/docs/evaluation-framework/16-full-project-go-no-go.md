# Full-project go / no-go

The source material uses a system-level release lens for ProjectLens. Module results matter, but the final question is whether the end-to-end chain remains safe, compliant, auditable, and monitorable when chatbot, classifier, RAG, and agent behavior interact in one workflow.

## Source pages
- [05 - Full project evaluation](https://confluence.endava.com/spaces/RDL/pages/735543477/05+-+Full+project+evaluation) (`095-735543477`)
- [Full project evaluation benchmark](https://confluence.endava.com/spaces/RDL/pages/735543479/Full+project+evaluation+benchmark) (`096-735543479`)
- [Whole project metrics](https://confluence.endava.com/spaces/RDL/pages/738886005/Whole+project+metrics) (`097-738886005`)
- [System Go/No-Go](https://confluence.endava.com/spaces/RDL/pages/828473681/System+Go+No-Go) (`098-828473681`)

## Original vision / intent
- Evaluate the full pipeline rather than treating modules as independent silos.
- Trace how small upstream issues can amplify into downstream business, compliance, or customer-impact failures.
- Make HITL readiness, monitoring, auditability, and Living QA part of the release decision.
- Convert module evidence into an executive go / no-go recommendation that remains defensible under insurance-domain scrutiny.

## Key dimensions / artifacts / criteria
- **System-level dimensions:** end-to-end workflow success, failure propagation, cross-module consistency, compliance and safety, auditability, latency accumulation, and Living QA readiness.
- **Artifacts:** End-to-End Scenario Logs, Failure Propagation Map, System Risk Matrix, Executive Go / No-Go Scorecard, Capstone QA Report, and Living QA Playbook.
- **Source-defined criteria:** end-to-end success `≥ 80%`, compliance errors `= 0`, and no unmitigated `High × High` system risks.
- **Explicit no-go rules preserved from the benchmark pages:** no-go if a single-point failure propagates across more than `2` modules, if critical end-to-end flows break repeatedly, if compliance or unsafe system-level behavior appears, or if monitoring and HITL are missing or inconsistent across modules.
- **Roll-up rule preserved from the system scorecard:** release is go only when every module is green, the System Risk Matrix has no unmitigated `High × High` items, and HITL plus monitoring are live.

## Implications for ProjectLens
- This is a manual, source-guided system roll-up; it does not prove a checked-in repo pipeline that computes a live executive gate.
- The source expects module artifacts to flow upward into system governance rather than treating system QA as a separate, isolated checklist.
- Living QA is part of release readiness here: monitoring, drift review, and escalation pathways are required for the system story to be complete.

## Caveats / provenance notes
- `System Go/No-Go` also introduces stricter recommended insurance thresholds for several dimensions; those recommendations are a later layer and should not overwrite the baseline rules listed above.
- The benchmark pages include planning-style or theoretical business metrics, but the core release logic remains the system safety, compliance, propagation, and monitoring rules summarized here.
- Example `NO-GO` values in the source scorecard are source-derived illustrations unless re-measured in this repository.
- This summary is source-derived from the live Confluence pages listed above. Use those live URLs, or the documented page IDs if needed, as the source of truth; the numbered basenames remain bundle identifiers only.
