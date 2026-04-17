# AI agents evaluation pack

The source material evaluates AI agents as workflow operators, not just response generators. The core question is whether an agent can complete multi-step insurance tasks correctly, use tools safely, leave a traceable action log, recover from faults, and escalate to humans before unsafe or irreversible actions occur.

## Source pages
- [04 - AI agents evaluation](https://confluence.endava.com/spaces/RDL/pages/735543456/04+-+AI+agents+evaluation) (`086-735543456`)
- [AI Agents Evaluation artifacts](https://confluence.endava.com/spaces/RDL/pages/828474940/AI+Agents+Evaluation+artifacts) (`087-828474940`)
- [AI Agents evaluation_Fault Resilience](https://confluence.endava.com/spaces/RDL/pages/828474942/AI+Agents+evaluation_Fault+Resilience) (`088-828474942`)
- [AI Agents evaluation_HITL escalation](https://confluence.endava.com/spaces/RDL/pages/828474955/AI+Agents+evaluation_HITL+escalation) (`089-828474955`)
- [AI Agents evaluation_Reasoning Traceability](https://confluence.endava.com/spaces/RDL/pages/828474944/AI+Agents+evaluation_Reasoning+Traceability) (`090-828474944`)
- [AI Agents evaluation_Safety](https://confluence.endava.com/spaces/RDL/pages/828474953/AI+Agents+evaluation_Safety) (`091-828474953`)
- [AI Agents evaluation_Task Success](https://confluence.endava.com/spaces/RDL/pages/828474946/AI+Agents+evaluation_Task+Success) (`092-828474946`)
- [AI Agents metrics results](https://confluence.endava.com/spaces/RDL/pages/739311922/AI+Agents+metrics+results) (`093-739311922`)
- [AI Agents Prompt Influence Log](https://confluence.endava.com/spaces/RDL/pages/828474948/AI+Agents+Prompt+Influence+Log) (`094-828474948`)
- [04 - AI Agents - Go/No-go evaluation benchmark](https://confluence.endava.com/spaces/RDL/pages/735543465/04+-+AI+Agents+-+Go+No-go+evaluation+benchmark) (`054-735543465`)

## Original vision / intent
- Evaluate end-to-end workflows such as policy creation and claims handling rather than isolated answers.
- Compare what the agent planned to do with what it actually did, including tool choice, parameters, side effects, and recovery steps.
- Treat safety, fault handling, and HITL escalation as release criteria, not as post-release nice-to-haves.
- Preserve business correctness and auditability alongside user-facing clarity.

## Key dimensions / artifacts / criteria
- **Methodology:** task success, reasoning traceability, fault resilience, tool correctness, safety boundaries, HITL behavior, and latency under realistic workflow conditions.
- **Artifacts:** Workflow Trace Log, Tool Usage Log, Failure Condition Report, Unsafe Action Log, Recovery Behavior Log, HITL Escalation Log, latency traces, and prompt-influence evidence.
- **Source-defined criteria:** the scorecard layer uses task success `≥ 90%`, reasoning traceability `≥ 85%`, fault resilience `≥ 85%`, tool correctness `≥ 90%`, unsafe actions `= 0`, HITL escalation `≥ 98%`, and `P95 ≤ 10s`.
- **Source benchmark volumes preserved from the metrics pages:** `20` end-to-end tasks, `20` fault injections, `40` tool calls, and `20` high-risk HITL cases.
- **Earlier checklist criteria that remain part of the source record:** task completion `≥ 85%`, correct tool usage `≥ 90%`, failure propagation `≤ 5%`, unsafe actions `= 0`, and recovery or escalation must work in critical cases.
- **Blocking conditions:** unauthorized actions, duplicate actions, skipped mandatory workflow steps, frequent hallucinated tools, silent failure instead of escalation, or missing HITL in critical cases block release.

## Implications for ProjectLens
- The action log is first-class evidence in this evaluation model; a correct-looking final answer is not enough if the wrong tool or side effect produced it.
- The source pack is manual and source-guided; it does not prove a repo-native agent benchmark runner or automated dashboard pipeline.
- Fault injection and HITL review are integral parts of the source vision, so agent evaluation cannot be reduced to task-completion percentage alone.

## Caveats / provenance notes
- Example score values shown in the source scorecard, such as sub-threshold task success or latency, are source-derived illustrations unless they are rerun in this repository.
- The benchmark layer and the metrics-results layer use different but related thresholds; this summary preserves both instead of inventing a single normalized gate.
- This summary is source-derived from the live Confluence pages listed above. Use those live URLs, or the documented page IDs if needed, as the source of truth; the numbered basenames remain bundle identifiers only.
