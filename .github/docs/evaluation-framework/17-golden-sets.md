# Golden sets

The source material defines golden sets as small, fixed, versioned must-pass suites that anchor release decisions before broader benchmark roll-ups. They are travel-insurance-specific early-warning suites, meant to be rerun after meaningful changes and reviewed by humans when outcomes are borderline or safety-sensitive.

## Source pages
- [06 - Golden Set](https://confluence.endava.com/spaces/RDL/pages/828473687/06+-+Golden+Set) (`099-828473687`)
- [01 - Chatbot - Golden Set](https://confluence.endava.com/spaces/RDL/pages/828473689/01+-+Chatbot+-+Golden+Set) (`100-828473689`)
- [02 - RAG - Golden Set](https://confluence.endava.com/spaces/RDL/pages/828473692/02+-+RAG+-+Golden+Set) (`101-828473692`)
- [03 - Classifier - Golden Set](https://confluence.endava.com/spaces/RDL/pages/828473694/03+-+Classifier+-+Golden+Set) (`102-828473694`)
- [04 - AI Agents - Golden Set](https://confluence.endava.com/spaces/RDL/pages/828473697/04+-+AI+Agents+-+Golden+Set) (`103-828473697`)

## Original vision / intent
- Use small, fixed suites as repeatable regression anchors for the most important module behaviors.
- Rerun the relevant suite whenever prompts, models, data, retrieval settings, tools, APIs, or routing logic change materially.
- Send borderline or unclear outcomes to HITL review instead of forcing them into false pass or fail labels.
- Version the suites so new expectations remain auditable rather than silently replacing the old ones.

## Key dimensions / artifacts / criteria
- **Versioned must-pass suites:** Chatbot – Travel Golden Set `v1.0`, RAG – Travel Golden Set `v1.0`, Topic Classifier – Travel Golden Set `v1.0`, and AI Agent – Travel Golden Set `v1.0`, with later changes tracked through per-module changelogs.
- **Module coverage:** chatbot cases cover prompt robustness, usefulness, conversation flow, adversarial resistance, and safety anchors; RAG cases cover retrieval quality, faithfulness, citation correctness, and hallucination control; classifier cases cover routing or label accuracy, edge cases, and calibration; agent cases cover end-to-end policy creation and claims workflows, action logs, duplicates, and escalation behavior.
- **Rerun triggers preserved from the source:** chatbot changes include new models, prompt templates, policy rules, or major config changes; RAG changes include document set, chunking or preprocessing, embeddings, retrieval parameters, and prompt wiring; classifier changes include model, thresholds, features, pre- or post-processing, routing logic, or new downstream flows; agent changes include prompt or role changes, planning logic, tool or API schema changes, critical preconditions, or new capabilities.
- **Execution rules:** chatbot Session `2` and `3` cases are rerun `3` times for consistency; adversarial and safety cases are typically single-run but closely reviewed; all suites log pass or fail plus scores, notes, citations, labels, or tool outcomes as applicable; borderline outcomes are flagged for HITL review.
- **Blocking conditions:** any chatbot safety-anchor failure is an automatic no-go until fixed and re-tested; high-severity retrieval or grounding failures and wrong citations block RAG release; high-severity classifier misrouting or bias patterns trigger blocking review; agent unauthorized actions, duplicate policies or claims, bypassed approvals, or missing escalation block release.
- **Source placeholders intentionally preserved:** the RAG golden-set tables include unresolved criteria such as `≥ X%` of key documents present, which should remain placeholders rather than being normalized into invented final numbers.

## Implications for ProjectLens
- Golden sets are manual, source-guided anchor suites rather than full regression inventories.
- The source makes the travel-insurance scope explicit; other product lines are expected to get separate extensions or new golden sets.
- Dashboard and go / no-go pages aggregate the outcomes, but the golden sets are where the must-pass examples and rerun triggers are defined.

## Caveats / provenance notes
- The classifier golden-set material mixes topic-routing and fraud-style examples, so the safest summary is the shared evidence model rather than one overly specific taxonomy claim.
- ProjectLens has a partial repo-measured RAG surface elsewhere, but that is not the same as the travel-insurance golden set described here.
- This summary is source-derived from the live Confluence pages listed above. Use those live URLs, or the documented page IDs if needed, as the source of truth; the numbered basenames remain bundle identifiers only.
