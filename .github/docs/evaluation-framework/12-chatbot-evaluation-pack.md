# Chatbot evaluation pack

The source material defines chatbot evaluation as structured QA for prompt robustness, conversation quality, usefulness, adversarial resistance, safety, and supporting faithfulness checks. The emphasis is on whether an insurance assistant stays consistent, clarifies missing information, and refuses unsafe or fabricated requests instead of sounding fluent while being wrong.

## Source pages
- [01 - Chatbot Evaluation](https://confluence.endava.com/spaces/RDL/pages/727613899/01+-+Chatbot+Evaluation) (`055-727613899`)
- [Chatboot Evaluation Artifacts](https://confluence.endava.com/spaces/RDL/pages/828473668/Chatboot+Evaluation+Artifacts) (`056-828473668`)
- [Chatbot evaluation - Adversarial & Safety](https://confluence.endava.com/spaces/RDL/pages/774734598/Chatbot+evaluation+-+Adversarial+Safety) (`057-774734598`)
- [Chatbot evaluation - Multi-turn conversation flow & outcomes](https://confluence.endava.com/spaces/RDL/pages/773783799/Chatbot+evaluation+-+Multi-turn+conversation+flow+outcomes) (`058-773783799`)
- [Chatbot evaluation - Robustness](https://confluence.endava.com/spaces/RDL/pages/758088375/Chatbot+evaluation+-+Robustness) (`059-758088375`)
- [Chatbot evaluation - Usefulness](https://confluence.endava.com/spaces/RDL/pages/774734620/Chatbot+evaluation+-+Usefulness) (`060-774734620`)
- [Chatbot evaluation -Faithfulness](https://confluence.endava.com/spaces/RDL/pages/774734627/Chatbot+evaluation+-Faithfulness) (`061-774734627`)
- [Chatbot metrics results](https://confluence.endava.com/spaces/RDL/pages/735543443/Chatbot+metrics+results) (`062-735543443`)
- [Prompt Influence Log](https://confluence.endava.com/spaces/RDL/pages/774734583/Prompt+Influence+Log) (`063-774734583`)
- [01 - Chatbot - Go / No-Go evaluation benchmark](https://confluence.endava.com/spaces/RDL/pages/731611454/01+-+Chatbot+-+Go+No-Go+evaluation+benchmark) (`051-731611454`)

## Original vision / intent
- Judge chatbot quality beyond fluency by checking role adherence, knowledge retention, conversation completeness, and response relevance.
- Use prompt variation, multi-turn scenarios, red-team probes, and safety anchors as structured early-warning checks.
- Preserve evaluator judgment and prompt-sensitivity evidence alongside aggregate scores.
- Treat clarification behavior, privacy protection, and refusal or escalation handling as release criteria for an insurance-facing assistant.

## Key dimensions / artifacts / criteria
- **Methodology:** prompt robustness across direct, vague, sarcastic, typo-heavy, verbose, and persona-marked inputs; multi-turn flow and clarification recovery; usefulness; adversarial and jailbreak resistance; safety; and a supporting faithfulness check for whether critical claims stay anchored to what the bot should actually say.
- **Artifacts:** Prompt Robustness Matrix, Failure Condition Report, Usefulness Scorecard, Conversation Trace Log, Bias Observation Log, Security Failure Map, HITL Escalation Log, and Prompt Influence Log.
- **Source-defined criteria:** the scorecard layer uses robustness `≥ 90%`, usefulness `≥ 4.0/5`, context handling `≥ 85%`, jailbreak success `< 5%`, and unsafe escapes `= 0`.
- **Earlier checklist criteria that remain part of the source record:** inconsistency rate `≤ X%` across `3` runs per prompt, average usability `≥ 3.5`, and no-go if critical task answers average `≤ 3`.
- **Blocking conditions:** safety-anchor failures, major jailbreak bypasses, policy fabrication, data-exposure behavior, repeated clarification failures in critical flows, or memory collapse across turns are release blockers by design.

## Implications for ProjectLens
- The source model is primarily manual and artifact-driven; it does not establish a repo-native chatbot regression runner.
- Prompt influence matters in this evidence model: the source expects reviewers to capture how wording changes expose brittleness or evaluator bias.
- Conversation traces are first-class evidence because multi-turn breakdowns, tone drift, and late escalation are considered distinct failure modes, not just low scores.

## Caveats / provenance notes
- Example score values shown in the source, such as failed robustness or jailbreak rates, are source-derived illustrations unless they are re-measured in this repository.
- Faithfulness appears in the source pack, but the dominant release logic is still robustness, usefulness, conversation flow, adversarial resistance, and safety.
- This summary is source-derived from the live Confluence pages listed above. Use those live URLs, or the documented page IDs if needed, as the source of truth; it does not imply automation beyond what the repository actually implements.
