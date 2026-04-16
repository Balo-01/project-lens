# Session 10: End-to-End System QA and Living QA Strategy

This workshop summary captures the original Session 10 intent: bring the whole AI pipeline together, expose how failures propagate across components, and define a continuous QA strategy that continues after release.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Session 10: End-to-End System QA & Living QA Strategy](https://confluence.endava.com/spaces/RDL/pages/732922142/Session+10+End-to-End+System+QA+Living+QA+Strategy) — basename `124-732922142-Session_10_End-to-End_System_QA_Living_QA_Strategy` (page ID `732922142`)

## Original vision / session intent

Session 10 served as the capstone workshop. It asked testers to evaluate a connected pipeline of **Chatbot -> Classifier -> RAG -> Agent**, map where failures begin versus where they become critical, and design a "Living QA" approach for post-release drift, bias, and safety monitoring.

## Key takeaways

- The session emphasized **component interaction** and **risk propagation**, where a small upstream defect can become a larger downstream failure.
- A representative end-to-end scenario followed a user refund request through chatbot intake, classifier labeling, RAG retrieval, and agent decision-making.
- Participants were meant to split by module, run the shared scenario, and combine their findings into a **Failure Propagation Map**.
- The workshop treated **Living QA** as an ongoing practice, including daily or periodic checks for **drift**, **bias**, and **safety regression** after deployment.
- Expected artifacts included a **System Risk Matrix**, **Failure Flow Diagram**, **Capstone QA Report**, and **Living QA Playbook**.
- Reflection centered on what real users would experience, where failures could have been caught earlier, and what the earliest warning signs in production would be.

## Implications for ProjectLens work

- ProjectLens should evaluate modules both **individually** and as a **connected system**.
- QA reporting should show how one component's weakness affects the next, not just isolated defects.
- Production readiness should include a **Living QA Playbook** with monitoring checks, ownership, and escalation triggers.
- Drift, bias, and safety regression need to be treated as continuous operational concerns rather than one-time pre-release checks.
