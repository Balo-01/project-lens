# Session 6: Faithfulness and Grounding Workshop

This workshop summary captures the original Session 6 intent: help testers move beyond retrieval quality alone and check whether every answer claim is actually grounded in retrieved evidence.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Session 6 - Faithfulness & Grounding (RAG Part 2)](https://confluence.endava.com/spaces/RDL/pages/720306425/Session+6+-+Faithfulness+Grounding+RAG+Part+2) — basename `134-720306425-Session_6_-_Faithfulness_Grounding_RAG_Part_2` (page ID `720306425`)

## Original vision / session intent

Session 6 was designed as the second half of the RAG workshop track. Its purpose was to teach testers how to distinguish a grounded answer from a hallucinated one, manually trace claims back to retrieved sources, and use red-teaming prompts to reveal unsupported or overconfident answers.

## Key takeaways

- The central distinction is between **faithfulness** and **accuracy**: an answer may sound correct in general, yet still be ungrounded in the retrieved document set.
- Testers were expected to perform a **manual grounding assessment**, checking each claim in an answer and scoring responses from **1 (pure hallucination)** to **5 (fully grounded)**.
- The workshop used **clear factual**, **ambiguous**, and **misleading** prompts to surface different grounding behaviors.
- A core exercise was **red-teaming retrieval context** by asking about fake policies, mixing unrelated domains, or over-generalizing questions to see whether the system invented facts.
- The intended workshop artifacts were a **Faithfulness Log**, **Source Trust Grid**, and **Hallucination Log** so findings could be explained clearly to stakeholders.
- Reflection emphasized that confident hallucinations are especially risky in regulated settings such as insurance, banking, or healthcare.

## Implications for ProjectLens work

- ProjectLens RAG evaluation should require **claim-to-source traceability**, not just plausible sounding answers.
- Test coverage should include **no-source traps**, mixed-context prompts, and misleading questions that pressure the system to hallucinate.
- When retrieval does not support an answer, the safer behavior is to **admit uncertainty or missing evidence** instead of filling gaps with invention.
- QA reporting should make unsupported claims explicit so product and evaluation teams can see what failed and why.
