# Learning Materials and Workshops

This page distills the source-derived learning and workshop bundle family in `.github/docs/evaluation-framework/`, especially the `20-31` bundle range.

Use it for training context, workshop intent, and historical QA methods. Do **not** use it as repo-executable runtime, setup, deployment, or test-command guidance. For current repo behavior, stay in the other local repo guides first.

## Recommended read order

When you need learning or workshop context, use this order:

1. This page for the repo-guides summary of the learning/workshop track
2. [`../docs/README.md`](../docs/README.md) for the source-navigation map
3. [`../docs/evaluation-framework/000-UPLOAD-INDEX.md`](../docs/evaluation-framework/000-UPLOAD-INDEX.md) for the full source-derived bundle index
4. The matching source-derived bundle in [`.github/docs/evaluation-framework/`](../docs/evaluation-framework/)
5. The corresponding live Confluence page from the bundle's `## Source pages` section or documented page ID when you need exact wording, full tables, or the canonical source record

## What this source family covers

The `20-31` bundle family captures the ProjectLens training arc from AI-testing foundations into workshop-based evaluation for chatbot, RAG, classifier, agent, and end-to-end system QA.

### Foundations and mindset

Source bundles:

- [`20-learning-materials-foundations.md`](../docs/evaluation-framework/20-learning-materials-foundations.md)
- [`22-presentations-overview-session-00-01.md`](../docs/evaluation-framework/22-presentations-overview-session-00-01.md)
- [`23-session-02-robustness-workshop.md`](../docs/evaluation-framework/23-session-02-robustness-workshop.md)
- [`24-session-03-chatbot-qa-workshop.md`](../docs/evaluation-framework/24-session-03-chatbot-qa-workshop.md)
- [`25-session-04-adversarial-workshop.md`](../docs/evaluation-framework/25-session-04-adversarial-workshop.md)

Main takeaways:

- Start with the non-deterministic AI testing mindset before judging outputs.
- Treat prompts as QA surfaces, not just authoring details.
- Evaluate chatbot quality across whole conversations, not isolated turns.
- Use adversarial and jailbreak testing as structured security QA with explicit logging and severity.

### RAG-focused training

Source bundles:

- [`21-learning-materials-advanced.md`](../docs/evaluation-framework/21-learning-materials-advanced.md)
- [`26-session-05-rag-retrieval-workshop.md`](../docs/evaluation-framework/26-session-05-rag-retrieval-workshop.md)
- [`27-session-06-faithfulness-grounding-workshop.md`](../docs/evaluation-framework/27-session-06-faithfulness-grounding-workshop.md)

Main takeaways:

- Separate retrieval defects from generation defects.
- Judge retrieved context for relevance and sufficiency before scoring the answer.
- Require claim-to-source traceability and grounded behavior when evidence is missing or weak.
- Use misleading, ambiguous, and no-source prompts to expose hallucination risk.

### Classifier, agent, and system QA

Source bundles:

- [`28-session-07-classifier-workshop.md`](../docs/evaluation-framework/28-session-07-classifier-workshop.md)
- [`29-session-08-bias-calibration-workshop.md`](../docs/evaluation-framework/29-session-08-bias-calibration-workshop.md)
- [`30-session-09-agent-testing-workshop.md`](../docs/evaluation-framework/30-session-09-agent-testing-workshop.md)
- [`31-session-10-system-qa-workshop.md`](../docs/evaluation-framework/31-session-10-system-qa-workshop.md)

Main takeaways:

- Classifier QA should include borderline inputs, manual error analysis, and dataset-risk review.
- Bias and calibration work should check persona variation, overconfidence, and data-quality impact.
- Agent QA should trace multi-step planning, tool use, recovery behavior, and HITL escalation boundaries.
- System QA should map failure propagation across connected components and feed a living QA strategy after release.

## Practical ProjectLens interpretation

This source family is most useful for:

- onboarding reviewers to ProjectLens evaluation language and workshop intent,
- understanding where the current evaluation artifacts came from,
- tracing today’s evaluation surfaces back to their training roots,
- finding source-derived concepts that may deserve further local distillation.

It is less useful for:

- current setup or runtime commands,
- exact product behavior in the checked-in repo,
- deployment or operational procedures,
- deciding implementation details without cross-checking repo-local docs.

## Source quality caveats

The source-derived bundle family is uneven by design.

- Several workshop outcome pages are templates or lightly populated recording sheets rather than completed findings.
- The advanced bundle explicitly notes that some classifier and agent learning pages were still `WIP` at source time.
- The presentation/workshop materials are strongest as evaluation-method scaffolding, logging structure, and terminology rather than as benchmark result reports.

That means this page and the linked summaries should be read as orientation and provenance aids, not as evidence that a workshop outcome was completed in-repo.

## Bundle map

| Bundle | Focus | Use it for |
| --- | --- | --- |
| [`20`](../docs/evaluation-framework/20-learning-materials-foundations.md) | AI testing foundations | Shared vocabulary, mindset shift, prompt robustness, early chatbot QA framing |
| [`21`](../docs/evaluation-framework/21-learning-materials-advanced.md) | Advanced learning path | RAG depth plus roadmap context for classifier and agent topics |
| [`22`](../docs/evaluation-framework/22-presentations-overview-session-00-01.md) | Session onboarding | Session sequence, AI foundations, first AI-QA mindset artifacts |
| [`23`](../docs/evaluation-framework/23-session-02-robustness-workshop.md) | Prompt robustness | Prompt variation, stress testing, scoring matrices, failure logging |
| [`24`](../docs/evaluation-framework/24-session-03-chatbot-qa-workshop.md) | Chatbot conversation QA | Multi-turn flow, clarification, trust, and outcome evaluation |
| [`25`](../docs/evaluation-framework/25-session-04-adversarial-workshop.md) | Security and jailbreak testing | Attack categories, adversarial prompts, safe refusal and escalation |
| [`26`](../docs/evaluation-framework/26-session-05-rag-retrieval-workshop.md) | RAG retrieval QA | Relevance, sufficiency, retrieval-first scoring, metric vocabulary |
| [`27`](../docs/evaluation-framework/27-session-06-faithfulness-grounding-workshop.md) | RAG grounding QA | Claim-to-source checks, hallucination logging, grounded behavior |
| [`28`](../docs/evaluation-framework/28-session-07-classifier-workshop.md) | Classifier basics | Edge cases, confusion logging, dataset risk review |
| [`29`](../docs/evaluation-framework/29-session-08-bias-calibration-workshop.md) | Classifier fairness and calibration | Persona-variation testing, overconfidence risk, bias impact logging |
| [`30`](../docs/evaluation-framework/30-session-09-agent-testing-workshop.md) | Agent QA | Workflow tracing, tool-use review, fault injection, resilience |
| [`31`](../docs/evaluation-framework/31-session-10-system-qa-workshop.md) | End-to-end and living QA | Failure propagation, system risk framing, post-release QA strategy |

## Related local docs

For repo-accurate execution guidance, return to the main repo guides:

- [`README.md`](README.md)
- [`CONTENT_INDEX.md`](CONTENT_INDEX.md)
- [`evaluation-framework.md`](evaluation-framework.md)
- [`testing/golden-sets-and-evidence.md`](testing/golden-sets-and-evidence.md)
- [`testing/quality-gates.md`](testing/quality-gates.md)
