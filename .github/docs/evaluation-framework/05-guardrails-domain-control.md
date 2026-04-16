# Guardrails and Insurance Domain Control

This bundle defines how the assistant stays inside the insurance domain and how it responds to unsafe or adversarial interactions. It combines an insurance-only domain limiter, an investigation of guardrails tooling, a concrete NeMo Guardrails implementation, and a later bug-fix story that improves real conversational handling. The shared intent is to make refusal, redirection, and safety filtering predictable, observable, and compatible with normal insurance-focused conversation.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [\[Bug Fix\] Update the domain checker for a better filtering](https://confluence.endava.com/spaces/RDL/pages/773784072/Bug+Fix+Update+the+domain+checker+for+a+better+filtering) (`003-773784072`)
- [Implement Guardrails to Block Unsafe Inputs and Prompt Tampering Based on Guardrails Libraries](https://confluence.endava.com/spaces/RDL/pages/745046475/Implement+Guardrails+to+Block+Unsafe+Inputs+and+Prompt+Tampering+Based+on+Guardrails+Libraries) (`008-745046475`)
- [Domain Limiter - Insurance](https://confluence.endava.com/spaces/RDL/pages/745440158/Domain+Limiter+-+Insurance) (`019-745440158`)
- [Guardrail Investigation](https://confluence.endava.com/spaces/RDL/pages/733774107/Guardrail+Investigation) (`025-733774107`)

## Original vision / intent
- Keep the assistant focused on insurance topics and politely refuse unrelated requests.
- Block harmful, unsafe, or prompt-tampering inputs before they shape model behavior.
- Apply safety checks to model outputs as well as to user inputs.
- Log blocked or unsafe interactions clearly enough to support debugging and audit.
- Choose a runtime guardrails approach based on practical capability tradeoffs.
- Improve domain filtering so greetings, farewells, mixed-topic turns, and follow-up prompts are handled more naturally.

## Key ideas or workstreams
- Separate persona, tone, and domain-control concerns through dedicated prompt and routing utilities.
- Use a domain checker that can accept an insurance question, refuse it, or rewrite mixed content into an insurance-only form.
- Add a domain limiter that redirects users back toward valid insurance questions.
- Integrate NeMo Guardrails for runtime input and output safety controls.
- Keep custom domain logic as the primary insurance filter because the built-in domain behavior conflicted with project needs.
- Add conversation-aware handling for short follow-ups and cached supporting signals so valid insurance turns are not rejected just because they lack keywords.
- Preserve strong logging around guardrail decisions, violations, and fallback behavior.

## Important implementation or evaluation implications
- Domain control depends on conversation context, not just keyword matching in the latest turn.
- The design combines custom insurance-domain logic with a separate runtime safety layer instead of relying on one tool to do everything.
- Input-side guardrails may attempt a redirect or rewrite, while output-side guardrails are expected to block unsafe completions.
- Observability is part of the safety model because blocked or redirected behavior must be reviewable.
- The guardrail investigation distinguishes runtime control from schema enforcement and evaluation tooling, which affects future tool choices.

## Risks, caveats, or gaps
- Prompt wording and thresholds for refusal versus acceptance may still need iteration to reduce false positives and false negatives.
- Redirect attempts can still fail policy checks and fall back to a plain refusal.
- The later bug-fix source implies the earlier domain checker was too brittle in natural conversation.
