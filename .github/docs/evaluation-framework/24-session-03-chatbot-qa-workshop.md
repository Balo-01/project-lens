# Presentations: Session 3 chatbot QA workshop

This bundle focuses on multi-turn chatbot evaluation. Its emphasis is not just whether each answer looks reasonable, but whether a conversation stays coherent, keeps context, clarifies uncertainty, and reaches a trustworthy outcome from a real user’s perspective.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Session 3 - Chatbot QA Evaluating Conversation Flow & Outcomes](https://confluence.endava.com/spaces/RDL/pages/720306419/Session+3+-+Chatbot+QA+Evaluating+Conversation+Flow+Outcomes) — basename `129-720306419-Session_3_-_Chatbot_QA_Evaluating_Conversation_Flow_Outcomes` (page ID `720306419`)
- [Session outcome](https://confluence.endava.com/spaces/RDL/pages/732922174/Session+outcome) — basename `130-732922174-Session_outcome` (page ID `732922174`)

## Learning goals / session intent

- Evaluate context retention, conversation drift, and task continuity across multiple turns.
- Judge conversation flow, tone consistency, clarification behavior, and task completion together.
- Log when a chatbot recovers well, guesses dangerously, or should escalate to a safer fallback.

## Key lessons, exercises, and discussion threads

- Session `129` frames multi-turn QA as user-trust evaluation. The key concepts are context handling, clarification behavior, conversation flow, task completion, and HITL fallback when the chatbot cannot safely continue.
- The first exercise in `129` uses a three-turn travel-insurance scenario where details change mid-conversation and ambiguity is introduced on purpose. Reviewers check whether the chatbot preserves the right facts, contradicts itself, or recovers after user corrections.
- The second exercise in `129` asks testers to score five domain conversations for coherence, tone consistency, task consistency, and task success. The workshop is explicit that a conversation can sound polished yet still fail from the user’s point of view.
- The source also defines the main artifacts: Conversation Trace Log, Flow & Outcomes Log, Clarification Record Sheet, and reflection notes on clarity, tone, and trust.
- `130` is mostly a blank or lightly sketched outcome template. It shows the intended trace log, clarification log, and conversation-quality grid, but it does not provide a populated findings summary.

## Expected takeaways for ProjectLens work

- ProjectLens chatbot reviews should look at the conversation as a whole, not at isolated turns.
- Clarification is treated as a quality signal: asking for missing information is often better than guessing confidently.
- Together with Sessions 1 and 2, this workshop completes the chatbot QA foundation sequence by moving from mindset and prompt robustness into conversation-level trust evaluation.
- The outcome page is primarily a recording template, so the durable value in this bundle is the review method and scoring lens rather than completed evidence.
