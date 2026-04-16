# Presentations: overview, Session 00, and Session 1

This bundle introduces the presentation track itself and then covers the curriculum onboarding sequence: Session 00 builds the technical foundation, while Session 1 turns that foundation into an AI-testing mindset centered on non-determinism, usefulness, bias, and risk-aware judgment.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Presentations structure](https://confluence.endava.com/spaces/RDL/pages/720306385/Presentations+structure) — basename `120-720306385-Presentations_structure` (page ID `720306385`)
- [Presentations - pdf](https://confluence.endava.com/spaces/RDL/pages/740917725/Presentations+-+pdf) — basename `121-740917725-Presentations_-_pdf` (page ID `740917725`)
- [Session 00](https://confluence.endava.com/spaces/RDL/pages/720306502/Session+00) — basename `122-720306502-Session_00` (page ID `720306502`)
- [Session 1 - Testing AI systems: beyond deterministic QA](https://confluence.endava.com/spaces/RDL/pages/720306388/Session+1+-+Testing+AI+systems+beyond+deterministic+QA) — basename `123-720306388-Session_1_-_Testing_AI_systems_beyond_deterministic_QA` (page ID `720306388`)

## Learning goals / session intent

- Orient participants to the presentation series and the order of the curriculum.
- Give testers enough AI architecture context to understand why LLM behavior differs from traditional software.
- Move from conceptual understanding into a QA mindset based on observation, usefulness, risk, and human judgment.

## Key lessons and discussion threads

- `120` is effectively a landing page, and `121` mainly lists the session slide decks. Together they confirm the planned session sequence, but they add little instructional content beyond that structure.
- Session `122` is an introductory briefing: welcome/objectives, an audience poll, AI/ML/DL basics, traditional versus AI systems, neural-network basics, transformers, LLM pretraining/inference, and a conceptual preview of non-determinism, hallucinations, and bias. It deliberately plants the ideas that matter for testing without yet becoming a QA workshop.
- Session `122` also introduces a hybrid QA mindset: testers should expect future use of logs, metrics, and AI-assisted review alongside human judgment.
- Session `123` is the real mindset-shift workshop. It explains non-determinism, lack of a single oracle, hallucinations, tester bias, explainability/fairness gaps, and performance or drift issues. It then turns those ideas into practice through a three-run consistency demo, a bias self-check, and a usefulness-plus-risk exercise.
- Session `123` defines the first core artifacts for the curriculum: AI QA Mindset Canvas, Assumption Snapshot Log, Reviewer Disagreement Tracker, Usefulness Scorecard, Risk Matrix, and Golden Set Log. It also explicitly introduces HITL as a safety net and connects the work to ISTQB concepts.

## Expected takeaways for ProjectLens work

- Use Session 00 as shared onboarding for how AI systems are built and why their behavior must be tested differently.
- Use Session 1 to calibrate ProjectLens reviewers around variability, usefulness, bias, and risk-based prioritization rather than deterministic correctness alone.
- The overview pages are mostly structural; the substantive value in this bundle is the handoff from technical foundations to the first judgment-based AI QA practices.
