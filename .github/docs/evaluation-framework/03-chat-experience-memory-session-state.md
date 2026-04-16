# Chat Experience, Session Memory, and Conversation State

This bundle describes the intended chat experience for the ProjectLens prototype: a Streamlit interface with ordered conversation history, session-aware persistence, reset and new-conversation behavior, and visibility into token or cost usage. It also includes a memory-selection spike that argues simple recency windows are not enough for longer, assurance-oriented conversations. The combined intent is to make the chat flow usable today while pointing toward a more deliberate context-management strategy for future iterations.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [\[Story\] Add session-based chat history storage (in-memory + file)](https://confluence.endava.com/spaces/RDL/pages/732922327/Story+Add+session-based+chat+history+storage+in-memory+file) (`004-732922327`)
- [Add backend support for session reset / new conversation](https://confluence.endava.com/spaces/RDL/pages/727613649/Add+backend+support+for+session+reset+new+conversation) (`005-727613649`)
- [Build chatbot app in Streamlit](https://confluence.endava.com/spaces/RDL/pages/725451244/Build+chatbot+app+in+Streamlit) (`007-725451244`)
- [Chatbot memory (context selection)](https://confluence.endava.com/spaces/RDL/pages/727613501/Chatbot+memory+context+selection) (`009-727613501`)
- [Dashboard for Token Usage & Cost Tracking](https://confluence.endava.com/spaces/RDL/pages/725451397/Dashboard+for+Token+Usage+Cost+Tracking) (`015-725451397`)
- [Implement message history tracking in backend](https://confluence.endava.com/spaces/RDL/pages/728367593/Implement+message+history+tracking+in+backend) (`028-728367593`)
- [Implement message exchange and display logic in Streamlit app](https://confluence.endava.com/spaces/RDL/pages/740917739/Implement+message+exchange+and+display+logic+in+Streamlit+app) (`035-740917739`)

## Original vision / intent
- Deliver a usable Streamlit chat interface for sending, receiving, and reviewing messages.
- Preserve ordered multi-turn history within a session and associate it with a stable session identity.
- Allow users to reset the conversation cleanly and start a new session when needed.
- Keep context selection under control so useful history is retained without uncontrolled token growth.
- Add visibility into token usage and cost so operating tradeoffs can be understood.
- Keep the chat flow flexible enough to work with different model-integration paths.

## Key ideas or workstreams
- Build the Streamlit chat shell around greeting, message rendering, user input capture, response placeholders, and rerun-safe session state.
- Store conversation history in a structured way, with stable identifiers and ordered role-tagged messages.
- Add backend history-tracking logic that validates message roles and preserves insertion order.
- Introduce reset or new-conversation behavior that clears visible chat state and clears or replaces the associated session history.
- Route message processing through the configured model stack so the UI is not tied to a single implementation path.
- Explore memory strategies such as recency windows, rolling summaries, vector search, dialogue-state tracking, and hybrid selection methods.
- Compare observability options for token and cost tracking rather than assuming a single dashboard solution from the start.

## Important implementation or evaluation implications
- Session identity is the main link between UI state, stored history, retrieval of prior messages, and reset behavior.
- Correct message ordering and role validation are treated as part of system correctness.
- Context-management choices are product decisions as much as technical ones because they affect cost, continuity, and compliance-oriented conversations.
- The sources recommend a hybrid memory approach for stronger long-context performance, but the work described is only a partial step toward that target.
- The token-usage dashboard material is primarily a tooling evaluation and recommendation, not proof of a fully finished analytics layer.

## Risks, caveats, or gaps
- Rolling summaries are explicitly treated as lossy, which is a concern for assurance-style conversations.
- The reset and persistence design is centered on session identifiers rather than deeper authentication or multi-user isolation.
- Production hardening around operational model-call behavior was still an open area in the source material.
