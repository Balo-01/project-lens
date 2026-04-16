# Implementation Guide Summaries

This page is the implementation crosswalk for the current checked-in ProjectLens repo.

Use the provenance labels below whenever you update this page:

- `repo-accurate`: grounded in current checked-in code and runnable paths.
- `partial`: present in the repo, but not a complete or well-supported standalone workflow.
- `source-derived`: useful context from Confluence summaries or project history, not a current repo command surface.

## Summary Bundle Crosswalk

Use the summary bundles as context, not as a replacement for the code:

| Area | Primary summary bundles | How to use them safely |
| --- | --- | --- |
| chat/session flow | [03-chat-experience-memory-session-state](../docs/evaluation-framework/03-chat-experience-memory-session-state.md) | Good for intent and historical framing; verify all symbols against `app.py`, `scripts/backend.py`, and `utils/`. |
| prompting/personas | [04-prompting-personas-insurance-knowledge](../docs/evaluation-framework/04-prompting-personas-insurance-knowledge.md) | Use for rationale and product framing; the live prompt shapes are in `utils/prompt_utils.py` and friends. |
| guardrails/domain control | [05-guardrails-domain-control](../docs/evaluation-framework/05-guardrails-domain-control.md) | Use for provenance; the live guardrails entry points are `utils/guardrails_utils.py` plus `config/config_guardrails/`. |
| model stack/orchestration | [06-model-stack-orchestration](../docs/evaluation-framework/06-model-stack-orchestration.md) | Use for historical progression; the actual runtime selection is driven by `config/config.py` and `utils/chat_utils.py`. |
| RAG and ingestion | [07-rag-retrieval-implementation](../docs/evaluation-framework/07-rag-retrieval-implementation.md), [10-platform-refactoring-document-processing](../docs/evaluation-framework/10-platform-refactoring-document-processing.md) | Use for framing; verify commands and file paths against `scripts/document_processing/`, `scripts/vector_store/`, and `start.sh`. |
| agent/classifier context | [09-data-classifier-agent-implementation](../docs/evaluation-framework/09-data-classifier-agent-implementation.md) | Use for historical intent and datasets; do not promote training or benchmark claims to repo-accurate unless the repo exposes them directly. |
| broader project framing | [01-root-landing](../docs/evaluation-framework/01-root-landing.md), [32-project-scope-and-team](../docs/evaluation-framework/32-project-scope-and-team.md) | Use for scope and intent only. |

## Chat and Conversation Runtime

**Status:** `repo-accurate`

### Current runtime shape

- `app.py` owns the Streamlit chat shell:
  - session-state bootstrapping
  - persona selection
  - mode selection (`Basic`, `RAG`, `Agentic`)
  - message rendering
  - response dispatch
  - reference rendering
  - new-conversation reset behavior
- `scripts/backend.py` persists ordered conversation history as JSON files through `utils/message_history/`.
- `utils/openai_monitor.py` is instrumented once per session in `app.py`.
- `components/log_container.py` and `components/coverage_answer.py` provide reusable UI fragments used by the main app.
- `scripts/backend.py` writes those JSON files under `conversations/`; in Compose runs that directory is not volume-mounted, so history is container-local rather than persisted back into the host checkout.

### Developer-facing implications

- Session identity is central. `app.py` creates a `session_id`, persists it across reruns, and uses it for history plus agent resume behavior.
- Persona choice is part of the live runtime, not just a prompt note. The app blocks normal chat input until the user picks a persona.
- Mode is conversation-scoped. Once a user sends a message, the selected mode is locked until a new conversation starts.

### Important constraints

- Do not document a single monolithic chat handler; the app coordinates prompt generation, guardrails, retrieval, and answer generation across several helpers.
- Do not replace the checked-in flow with generic OpenAI examples in docs. The repo uses a mixed runtime: direct OpenAI, optional LangChain wrapping, and LangGraph.
- Treat the summary bundle for chat memory as `source-derived` rationale, not as the source of current function names.

## Prompting, Persona, Guardrails, and Model Invocation

**Status:** `repo-accurate` with `source-derived` product framing

### Current runtime shape

- `utils/prompt_utils.py` defines persona, tone, domain, greeting text, and `generate_system_prompt(...)`.
- `utils/prompt_builder.py` assembles retrieval-backed prompts for RAG and agentic flows.
- `utils/prompt_router.py`, `utils/persona_change_checker.py`, and `utils/tone_checker.py` support routing and behavioral checks around the main response flow.
- `utils/guardrails_utils.py` initializes NeMo Guardrails from `config/config_guardrails/` and applies both input and output checks.
- `utils/chat_utils.py` exposes the core model entry points:
  - `init_chatbot(...)`
  - `process_question(...)`
  - `answer_question(...)`
  - `run_chat(...)`
  - `run_chat_langchain(...)`
- `config/config.py` controls model choice. The current default is `ModelConfig.OPTION = "VANILLA"`, but the LangChain path is still implemented.

### Repo-accurate behavior worth calling out

- The vanilla path can invoke the `get_policy_details` tool against `data/insurance_policies_modf.csv` when a policy ID such as `POL-0004` is present.
- Domain control is layered:
  - prompt/domain routing helpers
  - NeMo input guardrails
  - NeMo output guardrails
- Persona changes should be implemented through the existing prompt and routing utilities, not by hardcoding new prompt text into `app.py`.

### Important constraints

- The source bundles describe the design intent for tone enforcement and domain control, but the current repo implementation lives in `utils/`.
- Do not document generic “insurance-only guardrails” behavior without checking both the prompt-level router and the NeMo rails behavior.
- Do not assume LangChain is the default path; the checked-in config defaults to vanilla OpenAI.

## RAG Runtime

**Status:** `repo-accurate`

### Ingestion path

- `scripts/document_processing/auto_ingest_documents.py` is the checked-in sync entry point.
- It scans only top-level `documents/*.pdf` and `documents/*.txt`.
- It deletes DB entries for filenames no longer present in `documents/` and ingests new filenames.
- `scripts/document_processing/embedding_documents.py` performs lower-level load, chunk, embed, and store work.
- `start.sh` runs `python -m scripts.document_processing.auto_ingest_documents` before launching Streamlit in the container flow.
- `data/vdb_init.sql` is mounted by `docker-compose.yml` to bootstrap the database on first container creation.

### Retrieval path

- `scripts/vector_store/search.py` provides:
  - exact search
  - cosine search
  - `EntityProcessor` for NER-assisted query handling
- `scripts/vector_store/retriever.py` drives the live retrieval flow used by the app:
  - mask entities with NER
  - run cosine retrieval
  - run exact retrieval for extracted entities
  - normalize and merge scores
  - rerank with the low-temperature model
  - optionally rewrite low-confidence queries and retry
- `app.py` stores the resulting chunks in session state and uses `components/coverage_answer.py` to show references.

### Important constraints

- `DocumentsRepository.query_similar_data(...)` exists, but it is not the whole RAG runtime used by `app.py`.
- The current sync script does not detect modified files with the same name; it handles new and removed filenames.
- Raw Confluence exports under `tmp/confluence/` are not part of the checked-in ingestion path.
- `.github/docs/staged-mirrors/` is a maintenance mirror, not part of the ingestion corpus; retrieval reads from top-level `documents/` after ingestion.

## Agentic Runtime

**Status:** `repo-accurate` at the routing level, `partial` for exhaustive workflow detail

### Current runtime shape

- `app.py` sends Agentic mode traffic into `scripts/langgraph/main_agent.py`.
- The LangGraph supervisor routes user input into:
  - `basic`
  - `insurance`
  - `policy`
  - `policy_create`
  - `claim`
  - `clarify`
- Human-in-the-loop clarification is implemented through LangGraph interrupt/resume behavior, with the Streamlit app storing the pending state in session variables.
- Travel-policy flow lives under `scripts/langgraph/travel_policy_agent/` and can generate PDF output in `out_policies/`.
- Travel-claims flow lives under `scripts/langgraph/travel_claims_agent/` and writes claim artifacts under `data/claims/`.

### Repo-accurate behavior worth calling out

- The agentic runtime still depends on the same shared prompt, guardrail, and retrieval utilities used by the rest of the app.
- The claims flow includes fraud-classifier nodes and routing inside the checked-in LangGraph implementation.
- The policy-creation route is implemented as a dedicated subgraph, not as a special case inside the Streamlit UI.
- Only the retrieval-backed agentic branches require the DB plus an ingested `documents/` corpus. The `basic` branch does not call retrieval, and `policy_create` routes into its own subgraph instead of the shared RAG pipeline.

### Important constraints

- Treat the live LangGraph files as the source of truth for current behavior, not the older design documents.
- Do not collapse `policy`, `policy_create`, and `insurance` into one generic “policy agent” concept in docs; the checked-in supervisor distinguishes them.
- There is no single repo-standard golden-set runner for the full agentic workflow.

## Fraud Classifier and Dataset Surfaces

**Status:** `partial`

### What exists in the repo

- `data/fraud_classification_dataset.csv` provides fraud-labeled examples.
- `utils/fraud_classifier.py` loads a local classifier from `models/deberta_v3_base_fraud_classifier`.
- `utils/fraud_routing.py` exposes conversation-level fraud classification helpers.
- The travel claims graph uses fraud-related nodes and routing under `scripts/langgraph/travel_claims_agent/`.

### What remains source-derived or incomplete as a repo-standard workflow

- The repo does not expose a documented training command as a supported developer workflow.
- The repo guides do not define a classifier benchmark runner comparable to `scripts/RAG_eval/rag_eval.py`.
- Historical training and calibration details belong to the Confluence-derived summary bundle unless the repo grows a checked-in training surface.

## Evaluation and Operational Surfaces

**Status:** mixed

### Checked-in runnable or inspectable surfaces

- `utils/usage/tests/` for lightweight unit tests.
- `utils/copilot_sdk/` for `.github` knowledge-base parsing, registry assembly, routing, provenance, and safe execution adapters used by the maintainer/evaluator SDK tooling.
- `scripts/copilot_sdk/main.py` for registry inspection, deterministic routing, and optional Copilot SDK sessions over the `.github` control-plane surfaces.
- `config/copilot_sdk.py` for maintainer/evaluator SDK defaults and deny-by-default permission flags (`shell`, `write`, `url`, `mcp`).
- `scripts/RAG_eval/rag_eval.py` for local RAG evaluation.
- `scripts/chatbot_eval/` for partial metric and example assets, not a fully documented repo-standard evaluation workflow.
- `logs/openai_monitor.log` and `logs/fraud_debug_log.jsonl` as runtime observability artifacts when those flows are exercised.

### MCP roadmap status

- **Status:** `partial`
- MCP support is roadmap-only in the current repo. There is no checked-in runnable MCP configuration or documented executable MCP workflow.
- The existing SDK foundation only establishes where future MCP work would fit:
  - permission gating in `config/copilot_sdk.py` and `utils/copilot_sdk/session_runner.py`
  - custom-agent/tool wiring in `utils/copilot_sdk/agent_factory.py` and `utils/copilot_sdk/tools.py`
  - maintainer-facing entrypoint exposure in `scripts/copilot_sdk/main.py`
- Preserve the current guardrails if this area evolves:
  - keep MCP opt-in rather than assumed-on
  - do not claim Streamlit, Compose, or repo-guides commands support MCP until the repo actually checks in and validates that path
  - keep cloud-agent customization references as future integration context, not evidence of a live repo feature

### Still mainly manual or source-defined

- broad chatbot golden-set evaluation
- classifier benchmark governance
- full agentic benchmark coverage
- whole-project scorecard roll-up described in the summary/evaluation material

Use the evaluation repo-guide surfaces as the main authority for evaluation governance. Use [08-evaluation-instrumentation-performance](../docs/evaluation-framework/08-evaluation-instrumentation-performance.md) only as supporting provenance.

## Working Rules for Future Updates

- Verify every command, file path, and symbol against the repo before documenting it.
- When repo behavior and source-derived history diverge, document the repo behavior first and label the historical material explicitly.
- Prefer path-based runtime maps over pseudo-code when the repo already exposes the real entry points.
- Keep this page coupled with:
  - [Repository Structure](repository-structure.md)
  - [Development Process](development-process.md)
  - [Developer Guide](role-guides/developer-guide.md)
