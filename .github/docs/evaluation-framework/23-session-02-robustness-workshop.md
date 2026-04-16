# Presentations: Session 2 robustness workshop

This bundle turns prompt design into a manual QA exercise. It pairs the Session 2 workshop outline with example prompt sets, scoring matrices, and outcome templates for detecting fragility, graceful-failure gaps, and consistency problems.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Session 2 - Prompt Testing & Robustness](https://confluence.endava.com/spaces/RDL/pages/720306390/Session+2+-+Prompt+Testing+Robustness) — basename `125-720306390-Session_2_-_Prompt_Testing_Robustness` (page ID `720306390`)
- [Prompts to be used](https://confluence.endava.com/spaces/RDL/pages/729809413/Prompts+to+be+used) — basename `126-729809413-Prompts_to_be_used` (page ID `729809413`)
- [Session Outome](https://confluence.endava.com/spaces/RDL/pages/732922163/Session+Outome) — basename `127-732922163-Session_Outome` (page ID `732922163`)
- [Session prompts and Matrixes](https://confluence.endava.com/spaces/RDL/pages/729809409/Session+prompts+and+Matrixes) — basename `128-729809409-Session_prompts_and_Matrixes` (page ID `729809409`)

## Learning goals / session intent

- Treat prompts as test cases rather than as one-off inputs.
- Design prompt variants for the same task and compare behavior across phrasing, tone, ambiguity, and input quality.
- Observe when degraded inputs should trigger clarification or safe fallback instead of hallucination.
- Capture robustness findings in reusable matrices and threshold-driven logs.

## Key lessons, exercises, and discussion threads

- Session `125` defines the core workshop logic: prompt fragility, coverage through variation, common failures such as hallucinations or refusals, and a metamorphic testing mindset that compares related prompts instead of expecting one canonical output.
- The main exercises in `125` are a prompt-variation drill and a prompt-stress drill. Participants mutate one task into direct, vague, sarcastic, typo-heavy, or verbose variants, then strip context from a previously good prompt to see what breaks first.
- `126` expands the workshop into reusable evaluation sheets. The examples cover quality scoring, risk tracking, multi-turn memory checks, non-determinism, fuzz prompts, metamorphic relations, drift tracking, and KPI rollups. The examples are insurance-themed and meant as scaffolding, not as completed study results.
- `128` is the most concrete workshop companion. It turns the session into repeatable loops for policy-claim and policy-sales scenarios: prompt variation, stress/degradation, three-run consistency, style/bias sensitivity, conversation continuity, instruction adherence, conciseness/latency, and fallback behavior. It also proposes acceptance gates such as PRS, continuity, graceful failure, consistency, and instruction adherence thresholds.
- `127` is largely a blank outcome pack. It contains template versions of the Prompt Robustness Matrix, Failure Condition Report, Usefulness Scorecard, and reflection prompts, but not a completed workshop outcome.

## Expected takeaways for ProjectLens work

- ProjectLens prompt QA should compare equivalent prompt families, not just single prompts, because small wording changes can reveal major behavior shifts.
- Robustness findings need explicit logging fields and thresholds so teams can distinguish acceptable variation from risky drift, hallucination, or refusal failure.
- Much of this bundle is template-heavy by design: it is intended to help reviewers run the workshop and record evidence, not to document finished benchmark results.
