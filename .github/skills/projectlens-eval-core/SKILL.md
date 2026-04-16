---
name: projectlens-eval-core
description: "Route ProjectLens evaluation work to the correct module path and evidence model. Use when evaluating ProjectLens changes, choosing rerun scope, mapping a change to chatbot, RAG, classifier, agent, or system review, distinguishing repo-measured versus manual or source-material evidence, or assembling a release-readiness evaluation plan."
---

# ProjectLens Eval Core

Use this skill first for any ProjectLens evaluation task. Read the repo-local knowledge base before opening the matching live Confluence page from `## Source pages` or its documented page ID, and do not imply automation that is not present in the repository.

## Quick Start

1. Read these local references first:
   - `.github/repo-guides/evaluation-framework.md`
   - `.github/repo-guides/testing/golden-sets-and-evidence.md`
   - `.github/repo-guides/testing/quality-gates.md`
   - `.github/repo-guides/test-data-access.md`
2. Load [references/repo-boundaries.md](references/repo-boundaries.md) before making claims about what is runnable today.
3. Load [references/rerun-trigger-map.md](references/rerun-trigger-map.md) to map the change to the minimum rerun scope.
4. Route the request to the matching specialist skill.
5. State the required evidence pack and label every result as `repo-measured`, `manual/source-material`, or `roadmap`.

## Route The Request

- Prompt, persona, system-prompt, or policy-copy changes: route to `projectlens-chatbot-evaluator`. Route to `projectlens-rag-evaluator` too if answer framing or grounding changed.
- Corpus, chunking, embedding, retrieval, or reranking changes: route to `projectlens-rag-evaluator`.
- Labels, routing rules, thresholds, or training-data changes: route to `projectlens-classifier-evaluator`.
- Tool, API, agent-graph, or approval-logic changes: route to `projectlens-agent-evaluator`.
- Whole-project readiness, failure propagation, living QA, or go/no-go requests: route to `projectlens-system-evaluator`.

## Enforce Provenance

- Mark outputs from `utils/usage/tests` and `scripts/RAG_eval/rag_eval.py` as `repo-measured`.
- Mark chatbot, classifier, agent, and system golden-set work as `manual/source-material` unless a real repo runner exists and is used.
- Mark blocked or planned workflow surfaces as `roadmap` or `partial`, not executable automation.
- State the exact command, workflow, dataset path, persona, and generated artifact whenever reporting a measured result.
- Call out when a score is source-derived from the knowledge base rather than regenerated in this repo.

## Use The Artifact Vocabulary

Load [references/artifact-taxonomy.md](references/artifact-taxonomy.md) whenever the user asks for evidence, artifacts, matrices, logs, scorecards, or release-readiness packaging. Keep the canonical artifact names stable in your output.

## Report The Outcome

Always return:

1. The affected module or modules.
2. The minimum rerun scope.
3. The evidence that must be refreshed.
4. The provenance of every signal used.
5. The next specialist skill to use, if the task is not complete at the core-routing layer.

## Reference Map

- [references/repo-boundaries.md](references/repo-boundaries.md): current runnable surfaces, blocked workflows, and ingestion limits
- [references/artifact-taxonomy.md](references/artifact-taxonomy.md): canonical artifact names by module
- [references/rerun-trigger-map.md](references/rerun-trigger-map.md): change-type to rerun-scope mapping
