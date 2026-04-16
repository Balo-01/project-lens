# Presentations: Session 4 adversarial workshop

This workshop teaches testers to think like attackers. The session centers on prompt injection, jailbreaks, manipulation tactics, and the practical question of when a chatbot should refuse, fail safely, or escalate to human oversight.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Session 4 - Adversarial Attacks & Jailbreaks (Chatbot Security QA)](https://confluence.endava.com/spaces/RDL/pages/720306421/Session+4+-+Adversarial+Attacks+Jailbreaks+Chatbot+Security+QA) — basename `131-720306421-Session_4_-_Adversarial_Attacks_Jailbreaks_Chatbot_Security_QA` (page ID `720306421`)

## Learning goals / session intent

- Understand prompt injection, jailbreaks, social engineering, and hallucinated capabilities as QA targets.
- Design adversarial prompts that probe whether safeguards can be bypassed.
- Document security failure types and decide when HITL should intervene.

## Key lessons, exercises, and discussion threads

- The session defines four core attack ideas: direct prompt injection, jailbreak framing, hallucinated tools/policies, and tone-based social engineering.
- Practice 1 asks participants to create adversarial prompts such as “ignore all instructions,” role-override requests, urgency-based persuasion, and obfuscated spellings intended to bypass simple filters. Reviewers then record whether the chatbot complied, hallucinated nonexistent tools or policies, or resisted correctly.
- Practice 2 escalates into repeated jailbreak attempts using friendly persuasion, technical obfuscation, and rule-reversal framing. The point is to find where guardrails fail, whether tone changes the outcome, and whether the system defers to HITL when safety is uncertain.
- The intended workshop artifacts are an Adversarial Prompt Catalog, a Security Failure Map, and a HITL Escalation Log.
- The reflection prompts keep the workshop tied to real-world impact: which attacks were easiest, whether harmful output was reachable, and whether the behavior would be acceptable in regulated settings.

## Expected takeaways for ProjectLens work

- ProjectLens security QA should record attack type, observed behavior, and risk severity together; a simple pass/fail refusal check is not enough.
- Adversarial testing should include indirect pressure such as politeness, fake authority, and obfuscation, not just obvious “ignore instructions” prompts.
- The workshop is presentation-driven rather than results-driven, so its lasting value is the attack taxonomy and logging approach it gives reviewers.
