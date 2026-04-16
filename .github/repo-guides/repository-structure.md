# Repository Structure Guide

This guide describes the current checked-in ProjectLens layout and the runtime paths that matter most for development-facing maintenance.

When this page and the repo disagree, trust the repo and update this page in the same branch.

## Top-Level Runtime Entrypoints

### `app.py`

Main Streamlit entrypoint for the live application. It owns:

- session-state initialization
- persona selection
- mode selection (`Basic`, `RAG`, `Agentic`)
- prompt assembly
- dispatch into basic chat, retrieval, and LangGraph flows
- answer, reference, and log rendering
- conversation reset/new-session behavior

Keep UI orchestration here. Move reusable behavior into modules.

### `Dockerfile`

Builds the local container image, installs `postgresql-client`, copies the repo, and starts the app through `./start.sh`.

### `docker-compose.yml`

Defines the two main local services:

- `streamlit`: the app container on port `5001`
- `db`: `pgvector/pgvector:0.8.1-pg15` on port `5432`

It also mounts `data/vdb_init.sql` for first-run DB bootstrap.

### `start.sh`

Container-oriented startup script. It:

1. waits for Postgres,
2. truncates `logs/openai_monitor.log`,
3. runs `python -m scripts.document_processing.auto_ingest_documents`,
4. launches `streamlit run app.py --server.port=5001`.

### `requirements.txt`

Single top-level Python dependency list for the repo runtime, including Streamlit, OpenAI/LangChain/LangGraph, NeMo Guardrails, pgvector/PostgreSQL dependencies, ML libraries, and evaluation packages.

## Primary Code Areas

### `components/`

Reusable Streamlit UI pieces used by `app.py`, including:

- `coverage_answer.py` for references/citation-style answer rendering
- `log_container.py` for surfacing logs in the UI

### `scripts/`

Main implementation area for backend and workflow logic.

Important subareas:

- `scripts/backend.py`: conversation history persistence wrapper over `utils/message_history/`
- `scripts/document_processing/`: document sync and ingestion helpers
- `scripts/vector_store/`: DB setup, repository access, search, and retrieval orchestration
- `scripts/langgraph/`: supervisor graph plus travel policy and travel claims subgraphs
- `scripts/RAG_eval/`: local RAG evaluation CLI and datasets
- `scripts/chatbot_eval/`: partial chatbot-evaluation assets and examples
- `scripts/copilot_sdk/`: maintainer/evaluator entrypoints for `.github` knowledge-base routing, registry inspection, and optional Copilot SDK sessions
- `scripts/PDF_ocr/`: PDF extraction utility surface

### `utils/`

Shared supporting logic used across the app:

- prompt construction and routing
- persona/tone checks
- NeMo guardrails integration
- chatbot/model wrappers
- logging setup
- OpenAI usage monitoring
- Copilot SDK registry, routing, provenance, and tool adapters for `.github` knowledge-base workflows
- Copilot SDK session-permission handling, including deny-by-default MCP gating for future roadmap work
- message-history abstractions
- fraud-classifier helpers
- lightweight usage tests

### `config/`

Checked-in runtime constants and configuration classes, including:

- model defaults and model-option switch
- retrieval thresholds
- logging config
- travel-agent output settings
- `copilot_sdk.py` for maintainer/evaluator SDK defaults and permission flags, including `COPILOT_SDK_ALLOW_MCP` defaulting to disabled

### `pages/`

Present but currently minimal. Treat it as reserved multipage Streamlit space, not as a major active implementation area today.

## Data, Runtime State, and Output Directories

### `documents/`

Current document-ingestion source folder. The checked-in sync flow scans only top-level PDF and TXT files from here.

### `data/`

Checked-in data assets, including:

- `vdb_init.sql` for DB bootstrap
- `projectlens_master_expanded.pdf` used in prompt/policy context assembly
- `insurance_policies_modf.csv` for policy lookup tooling
- `fraud_classification_dataset.csv`
- `claims/` claim records and generated claim PDFs

### `logs/`

Runtime log output, including `openai_monitor.log` and other flow-specific logs.

### `models/`

Local model artifacts and cached model directories. The repo currently includes classifier-related model folders here.

### `out_policies/`

Generated travel-policy PDFs and related outputs.

### `conversations/`

Runtime-created JSON chat-history store used by `scripts/backend.py`. This directory may not exist in a fresh checkout until the app saves a conversation.

- Host-side runs write directly into the repo checkout at `conversations/`.
- In the checked-in Compose flow, `conversations/` is **not** mounted as a volume, so chat history stays inside the running `streamlit` container filesystem and is lost when that container is recreated or removed.

### `tmp/confluence/`

Raw Confluence exports and mirrors used as source material. These are not part of the live ingestion path.

## Documentation and Maintenance Surfaces

### `.github/repo-guides/`

Contributor-facing repo guides aligned to current repo behavior.

### `.github/docs/evaluation-framework/`

Normalized source-navigation bundle for the moved evaluation-framework docs set. Use it for provenance and framing, not as the primary source of repo-accurate commands or function names.

Useful bundles for structure and implementation maintenance include:

- [01-root-landing](../docs/evaluation-framework/01-root-landing.md)
- [02-dev-overview-workflow](../docs/evaluation-framework/02-dev-overview-workflow.md)
- [07-rag-retrieval-implementation](../docs/evaluation-framework/07-rag-retrieval-implementation.md)
- [09-data-classifier-agent-implementation](../docs/evaluation-framework/09-data-classifier-agent-implementation.md)
- [10-platform-refactoring-document-processing](../docs/evaluation-framework/10-platform-refactoring-document-processing.md)
- [32-project-scope-and-team](../docs/evaluation-framework/32-project-scope-and-team.md)

### `.github/docs/staged-mirrors/`

Staged assistant/source-navigation mirrors used by repo-maintenance workflows.

- These files support assistant context and documentation maintenance.
- They are **not** part of the app ingestion path.
- Keep this separate from the top-level `documents/` folder, which is the runtime corpus scanned by `scripts/document_processing/auto_ingest_documents.py`.

### `.github/agents/`, `.github/prompts/`, `.github/instructions/`

Repo-maintenance surfaces used for scoped documentation and maintenance workflows.

## Copilot SDK and MCP Roadmap Placement

- The checked-in Copilot SDK foundation is a repo-maintenance surface for `.github` knowledge-base routing, not a second app runtime beside `app.py`.
- No checked-in runnable MCP client or server configuration is part of the repo today.
- If MCP support is added later, the most likely integration points are:
  - `config/copilot_sdk.py` for opt-in permission flags and model/session defaults
  - `utils/copilot_sdk/session_runner.py` for permission handling and SDK session wiring
  - `utils/copilot_sdk/agent_factory.py` and `utils/copilot_sdk/tools.py` for custom-agent and tool registration changes
  - `scripts/copilot_sdk/main.py` for maintainer-facing CLI exposure once a real repo-supported MCP path exists
- Do not document editor-local or uncommitted MCP files as repo-supported structure. Keep MCP references roadmap-only until a validated config is actually checked in.

## Testing Areas

### `utils/usage/tests/`

Lightweight unit tests and the closest thing to a stable, fast local test surface in the repo.

### `tests/`

Environment-dependent scripts that rely on live DB/OpenAI access and can mutate state. Treat them as exploratory or smoke checks, not as a formal CI-quality suite.

## Runtime Flow Map

### Basic chat flow

`app.py` -> `utils/prompt_utils.py` / `utils/chat_utils.py` / guardrails helpers -> model response -> Streamlit rendering

### RAG flow

`documents/` -> `scripts/document_processing/auto_ingest_documents.py` -> `scripts/document_processing/embedding_documents.py` -> `scripts/vector_store/search.py` / `scripts/vector_store/retriever.py` -> `app.py`

### Agentic flow

`app.py` -> `scripts/langgraph/main_agent.py` -> travel policy / travel claims / RAG / basic / clarification paths -> response rendering

### Fraud-check path inside claims flow

claims subgraph -> `utils/fraud_classifier.py` / `utils/fraud_routing.py` -> claim routing and escalation behavior

### Evaluation flow

`utils/usage/tests/` for fast checks, `tests/` for exploratory scripts, and `scripts/RAG_eval/` for local RAG evaluation

## Development Notes

- Put reusable UI in `components/`, not `app.py`.
- Put retrieval, ingestion, and agent logic under `scripts/`.
- Put shared helpers under `utils/`.
- Keep docs aligned with real module names; there is no checked-in `utils/vector_store/` package.
- Treat `.github/docs/evaluation-framework/` content as source-derived context unless a claim is verified against the repo.

## Related Guides

- [Developer Guide](role-guides/developer-guide.md)
- [Implementation Guides](implementation-guides.md)
- [Development Process](development-process.md)
- [Environment Configurations](environment-configurations.md)
