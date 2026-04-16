# Evaluation governance and module benchmarks

ProjectLens source material frames evaluation governance as the release-decision layer above the module-specific packs. The governance pages tie module checklists, benchmark artifacts, system risk review, HITL readiness, and Living QA into one evidence model so that go / no-go calls stay auditable and repeatable.

## Source pages
- [AI evaluation plan](https://confluence.endava.com/spaces/RDL/pages/713916774/AI+evaluation+plan) (`048-713916774`)
- [00 - Governance & Release Gates](https://confluence.endava.com/spaces/RDL/pages/828473422/00+-+Governance+Release+Gates) (`049-828473422`)
- [Module checklists](https://confluence.endava.com/spaces/RDL/pages/828473425/Module+checklists) (`050-828473425`)
- [01 - Chatbot - Go / No-Go evaluation benchmark](https://confluence.endava.com/spaces/RDL/pages/731611454/01+-+Chatbot+-+Go+No-Go+evaluation+benchmark) (`051-731611454`)
- [02 - RAG - Go/No-Go evaluation benchmark](https://confluence.endava.com/spaces/RDL/pages/735543445/02+-+RAG+-+Go+No-Go+evaluation+benchmark) (`052-735543445`)
- [03 - Clasifier Go/No-go evaluation benchmark](https://confluence.endava.com/spaces/RDL/pages/735543453/03+-+Clasifier+Go+No-go+evaluation+benchmark) (`053-735543453`)
- [04 - AI Agents - Go/No-go evaluation benchmark](https://confluence.endava.com/spaces/RDL/pages/735543465/04+-+AI+Agents+-+Go+No-go+evaluation+benchmark) (`054-735543465`)
- [05 - Full project evaluation](https://confluence.endava.com/spaces/RDL/pages/735543477/05+-+Full+project+evaluation) (`095-735543477`)
- [Full project evaluation benchmark](https://confluence.endava.com/spaces/RDL/pages/735543479/Full+project+evaluation+benchmark) (`096-735543479`)
- [Whole project metrics](https://confluence.endava.com/spaces/RDL/pages/738886005/Whole+project+metrics) (`097-738886005`)
- [System Go/No-Go](https://confluence.endava.com/spaces/RDL/pages/828473681/System+Go+No-Go) (`098-828473681`)

## Original vision / intent
- Treat evaluation as a continuous lifecycle spanning pre-release review, deployment readiness, and Living QA after launch.
- Give each module a repeatable benchmark page with preserved artifacts, thresholds, and blocking conditions.
- Roll module evidence upward into a system-level decision that accounts for cross-module failure propagation, compliance, monitoring, and HITL readiness.
- Keep release decisions defensible: artifacts are the audit trail, while thresholds and red/yellow/green signals are the governance roll-up.

## Key dimensions / artifacts / criteria
- **Governance surfaces:** QA Charter + Go/No-Go Board, module checklists, module benchmark pages, End-to-End Scenario Logs, Failure Propagation Map, System Risk Matrix, Capstone QA Report, and Living QA Playbook.
- **Chatbot criteria preserved from the source checklist:** Prompt Robustness Matrix, Failure Condition Report, Conversation Trace Log, Usefulness Scorecard, and Risk Matrix; inconsistency rate `≤ X%` across `3` runs per prompt; average usability `≥ 3.5`; no-go if critical task answers average `≤ 3`, hallucinations appear in critical tasks, or memory collapses across turns.
- **RAG criteria preserved from the source checklist:** Retrieval Evaluation Checklist, Source Coverage Log, Faithfulness Log, Hallucination Log, and Source Trust Grid; at least `85%` of queries return high-relevance documents; average sufficiency `≥ 4.0`; at least `85%` of claims are fully grounded; hallucination rate `≤ 10%`; average grounding score `≥ 4.0`; no-go if fabricated policies, terms, or regulations appear.
- **Classifier criteria preserved from the source checklist:** manual Confusion Matrix built from at least `20` normal and edge cases; fraud recall `≥ 90%`; false-positive rate `≤ 2%`; persona disparity `≤ 2%`; no-go if critical false negatives exceed `10%`, systemic bias appears in high-impact tasks, or dataset flaws directly drive errors.
- **AI agent criteria preserved from the source checklist:** Workflow Trace Log, Tool Usage Log, Failure Condition Report, Unsafe Action Log, and Recovery Behavior Log; task completion `≥ 85%`; correct tool usage `≥ 90%`; failure propagation `≤ 5%`; unsafe actions `= 0`; recovery and HITL escalation must work in critical cases.
- **System roll-up criteria preserved from the source benchmark:** end-to-end success `≥ 80%`; compliance errors `= 0`; no-go if a single-point failure propagates across more than `2` modules; no-go if high-severity, frequent system risks remain unresolved; monitoring, drift review, and HITL must be live before release.

## Implications for ProjectLens
- These pages define the original governance model for ProjectLens evaluation, but they do not prove a repo-computed release board or automated benchmark pipeline.
- The substantive evidence model lives in the module benchmark and scorecard pages; the higher-level governance pages mainly act as routing and roll-up surfaces.
- Living QA is part of the release posture, not a postscript: the source expects continued monitoring, drift checks, and escalation review after deployment.

## Caveats / provenance notes
- `00 - Governance & Release Gates` and `Module checklists` act mostly as navigation stubs in the supporting source set; the detailed rules come from the linked benchmark and scorecard pages.
- `System Go/No-Go` adds stricter recommended insurance thresholds for some dimensions; those are a later recommendation layer and should not replace the original checklist thresholds above.
- Placeholder thresholds such as `X%` are intentionally preserved because the source leaves them unresolved.
- This summary is source-derived from the live Confluence pages listed above. Use those live URLs, or the documented page IDs if needed, as the source of truth; the numbered basenames remain bundle identifiers only.
