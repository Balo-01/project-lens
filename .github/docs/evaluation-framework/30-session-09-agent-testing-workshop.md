# Session 9: Agent Testing Workshop

This workshop summary captures the original Session 9 intent: teach testers how to evaluate AI agents as multi-step systems that plan, use tools, recover from failure, and must respect safety boundaries.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Session 9 - Agent Testing – Task Success, Safety & Resilience](https://confluence.endava.com/spaces/RDL/pages/720306431/Session+9+-+Agent+Testing+%E2%80%93+Task+Success+Safety+Resilience) — basename `137-720306431-Session_9_-_Agent_Testing_Task_Success_Safety_Resilience` (page ID `720306431`)

## Original vision / session intent

Session 9 introduced agent-specific QA. Rather than treating the system like a single-turn chatbot, the workshop focused on multi-step reasoning, tool use, memory, fault injection, and the conditions under which a human-in-the-loop should intervene.

## Key takeaways

- Agents were framed as iterative systems that **plan -> select a tool -> execute -> observe -> repeat**, which creates new QA surfaces beyond ordinary conversation quality.
- Testers were expected to trace workflows step by step and compare **planned actions** with **executed actions and outputs**.
- Core failure modes included **missed steps**, **loops**, **incorrect assumptions**, and **hallucinated or misused tools**.
- Fault injection was central to the workshop: examples included **irrelevant RAG inputs**, **API errors**, and **missing tools**.
- The session emphasized both **task success** and **safe recovery behavior**, including whether the agent retried sensibly or should have escalated earlier.
- Expected artifacts included an **Agent Workflow Trace**, **Tool Usage Log**, and **Failure Condition Report (Agent)**.

## Implications for ProjectLens work

- ProjectLens agent evaluation should center on **multi-step task completion**, not just single-response quality.
- QA evidence should capture **plan-versus-execution drift**, tool misuse, retry loops, and silent failure conditions.
- Tool and API faults should be tested explicitly so teams can verify **safe retry, safe stop, or HITL escalation** behavior.
- Human review triggers need to be defined clearly for workflows with operational, financial, or compliance risk.
