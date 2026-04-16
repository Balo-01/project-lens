# Developer Guide

This guide is for the current checked-in ProjectLens repository. Treat it as repo-accurate onboarding guidance, not as a generic AI app template.

If this page and the code disagree, trust the code and then update this guide in the same branch.

## Choose the Right Source of Truth

Use the local repo first, then the summary bundles:

| Need | Primary source |
| --- | --- |
| setup, commands, runtime entrypoints | this guide plus checked-in repo files |
| structure and module map | [Repository Structure](../repository-structure.md) |
| implementation surfaces | [Implementation Guides](../implementation-guides.md) |
| historical framing for chat/session behavior | [03-chat-experience-memory-session-state](../../docs/evaluation-framework/03-chat-experience-memory-session-state.md) |
| historical framing for prompts/personas | [04-prompting-personas-insurance-knowledge](../../docs/evaluation-framework/04-prompting-personas-insurance-knowledge.md) |
| historical framing for guardrails | [05-guardrails-domain-control](../../docs/evaluation-framework/05-guardrails-domain-control.md) |
| historical framing for model stack/orchestration | [06-model-stack-orchestration](../../docs/evaluation-framework/06-model-stack-orchestration.md) |
| historical framing for RAG and ingestion | [07-rag-retrieval-implementation](../../docs/evaluation-framework/07-rag-retrieval-implementation.md), [10-platform-refactoring-document-processing](../../docs/evaluation-framework/10-platform-refactoring-document-processing.md) |
| historical framing for travel agents and fraud data | [09-data-classifier-agent-implementation](../../docs/evaluation-framework/09-data-classifier-agent-implementation.md) |
| broader project intent | [01-root-landing](../../docs/evaluation-framework/01-root-landing.md), [32-project-scope-and-team](../../docs/evaluation-framework/32-project-scope-and-team.md) |

Treat those summary bundles as `source-derived` context unless the claim is also verified in the repo.

## Quick Start for Developers

### 1. Create the virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 2. Create `.env` manually

There is no checked-in `.env.example` or `.env.local` template in this repo today. Create `.env` yourself with the variables the runtime actually reads **before** you run either host-side Python or Docker Compose.

For host-side Python against the Dockerized database:

```bash
OPENAI_API_KEY=<your_api_key>
DB_HOST=localhost
DB_NAME=ragdb
DB_USER=raguser
DB_PASSWORD=ragpass
```

For the full Compose app flow, the `streamlit` container instead needs:

```bash
OPENAI_API_KEY=<your_api_key>
DB_HOST=db
DB_NAME=ragdb
DB_USER=raguser
DB_PASSWORD=ragpass
```

There is no single checked-in `DB_HOST` value that works unchanged for both run styles. Use `localhost` for host-side Python and `db` for the Compose network, then switch the value before changing run style.

### 3. Start Postgres with pgvector

```bash
docker compose up -d db
docker compose exec db pg_isready
```

The checked-in database bootstrap is `data/vdb_init.sql`, mounted by `docker-compose.yml` when the `db` container is first created. There is no checked-in migration module to run after that.

### 4. Ingest documents when you need retrieval

```bash
python -m scripts.document_processing.auto_ingest_documents
```

This script currently scans only top-level `documents/*.pdf` and `documents/*.txt`. It does not read `.github/docs/staged-mirrors/`, and it does not automatically ingest raw Confluence exports from `tmp/confluence/`.

### 5. Run the app

```bash
streamlit run app.py --server.port=5001
```

Basic chat needs `OPENAI_API_KEY`.

- `RAG` needs the database plus an ingested top-level `documents/` corpus.
- `Agentic` is mixed: only retrieval-backed branches need the database plus ingested corpus. The `insurance` and `policy` routes use the shared retrieval pipeline, and the claims flow also contains retrieval-backed steps. The `basic` route does not require retrieval, and `policy_create` goes to its own subgraph instead of the shared RAG path.

### 6. Optional: run the full local container stack

```bash
docker compose up --build
```

Before running this, make sure the environment visible to Compose resolves `DB_HOST=db`; the same `.env` value used for host-side Python (`localhost`) will not work unchanged inside the `streamlit` container.

This uses `Dockerfile` plus `start.sh`. Inside the container flow, the app waits for Postgres, truncates `logs/openai_monitor.log`, ingests top-level `documents/`, and then starts Streamlit on port `5001`.

Conversation history still goes through `scripts/backend.py` into `conversations/`, but Compose does not mount that directory. In practice that means history survives Streamlit reruns inside the current container, but it is not persisted back into the host checkout and is lost when the app container is recreated.

## Runtime Map

### Core entry points

- `app.py`: Streamlit orchestration, session state, mode switching, prompt assembly, and response rendering.
- `scripts/backend.py`: conversation history in `conversations/` on host runs, or container-local JSON files in Compose runs unless you add your own volume.
- `utils/chat_utils.py`: chatbot initialization and answer flow helpers.
- `utils/prompt_utils.py`: persona, tone, domain, and system-prompt builders.
- `utils/guardrails_utils.py`: NeMo input/output guardrails integration.
- `config/config.py`: model selection defaults, retrieval thresholds, and travel-agent settings.

### Retrieval and ingestion

- `scripts/document_processing/auto_ingest_documents.py`: sync top-level `documents/` files into the database.
- `scripts/document_processing/embedding_documents.py`: lower-level load, chunk, embed, and store helpers.
- `scripts/vector_store/document_repository.py`: DB insert/list/get/delete plus embedding-backed similarity lookup.
- `scripts/vector_store/search.py`: exact and cosine search utilities.
- `scripts/vector_store/retriever.py`: query rewrite, merge, rerank, and final retrieval flow used by the app.

### Agentic workflow

- `scripts/langgraph/main_agent.py`: top-level LangGraph supervisor for Agentic mode.
- `scripts/langgraph/travel_claims_agent/`: travel claims workflow.
- `scripts/langgraph/travel_policy_agent/`: travel policy workflow.
- `utils/fraud_classifier.py` and `utils/fraud_routing.py`: fraud-classifier helpers used inside the claims flow.

### UI and observability helpers

- `components/coverage_answer.py`: reference display for retrieval-backed answers.
- `components/log_container.py`: sidebar log UI.
- `utils/openai_monitor.py`: usage and conversation instrumentation.

### Evaluation and tests

- `utils/usage/tests/`: lightweight unit tests.
- `config/copilot_sdk.py`: optional Copilot SDK defaults and permission flags for maintainer/evaluator sessions.
- `utils/copilot_sdk/`: `.github` knowledge-base registry, routing, provenance, and tool adapters for maintainer/evaluator SDK workflows.
- `tests/test.py` and `tests/test_search.py`: environment-dependent exploratory scripts, not stable CI-quality test suites.
- `scripts/RAG_eval/rag_eval.py`: local RAG evaluator CLI.
- `scripts/copilot_sdk/main.py`: optional maintainer/evaluator entrypoint for `.github` knowledge-base routing, registry inspection, and Copilot SDK sessions.
- `scripts/chatbot_eval/`: partial evaluation assets and examples, not a documented standard repo runner.

## Common Development Tasks

### Update prompts or tone behavior

- Start in `utils/prompt_utils.py` for shared prompt building.
- Check `utils/prompt_router.py`, `utils/tone_checker.py`, and `utils/persona_change_checker.py` if the change affects routing or validation.
- Confirm the resulting flow still works in `app.py`.

### Update retrieval behavior

- Change ingestion and chunking in `scripts/document_processing/`.
- Change repository access in `scripts/vector_store/document_repository.py`.
- Change exact search, cosine search, rewrite, merge, or rerank logic in `scripts/vector_store/search.py` and `scripts/vector_store/retriever.py`.
- Re-run ingestion before evaluating retrieval changes against the current database.
- Remember that file sync is name-based today; modified files with the same name are not automatically reprocessed by the sync script.

### Update agentic behavior

- Use `app.py` and `scripts/langgraph/main_agent.py` as the primary entry points.
- Follow the travel claims and travel policy subgraphs rather than adding agent logic to the UI layer.
- Keep guardrail behavior aligned with the existing input/output checks.
- If you touch claims-fraud logic, inspect both `scripts/langgraph/travel_claims_agent/` and `utils/fraud_classifier.py`.

### Inspect `.github` knowledge-base routing

- Use `python -m scripts.copilot_sdk.main registry` to inspect the normalized `.github` surface registry.
- Use `python -m scripts.copilot_sdk.main route "<task>"` to see which repo-guides or evaluation agents the deterministic router selects.
- Use `python -m scripts.copilot_sdk.main run "<task>"` only after the SDK dependency and Copilot authentication flow are available in your environment.
- Treat MCP as roadmap-only for now: there is no checked-in runnable MCP config in this repo, and no developer workflow here should imply one exists.
- If future MCP or cloud-agent customization work lands, wire and document it through `config/copilot_sdk.py`, `utils/copilot_sdk/session_runner.py`, and the existing `utils/copilot_sdk/` registration surfaces instead of inventing a parallel runtime path.

### Add documents to the RAG corpus

1. Place PDF or TXT files in the top-level `documents/` folder.
2. Run `python -m scripts.document_processing.auto_ingest_documents`.
3. Re-run the retrieval flow or `scripts/RAG_eval/rag_eval.py` if you changed corpus content materially.

Do not use `.github/docs/staged-mirrors/` for app retrieval input; that mirror is for assistant and source-navigation maintenance, not the live corpus.

## Testing and Validation

### Fast baseline

```bash
python3 -m unittest discover utils/usage/tests
```

### Additional SDK routing tests

```bash
python3 -m unittest discover utils/copilot_sdk/tests
```

### Environment-dependent scripts

```bash
python3 -m tests.test
python3 -m tests.test_search
```

These scripts use live database and OpenAI dependencies. Both are exploratory and can mutate DB state, so do not treat them as release-quality test gates.

### Local RAG evaluation

```bash
python3 -m scripts.RAG_eval.rag_eval \
  --data_path scripts/RAG_eval/insurance_questions.jsonl \
  --persona policyholder
```

Use this only after DB setup and document ingestion are working.

## Common Issues

### Database connection errors

- If you run Python on the host, `DB_HOST` should usually be `localhost`.
- If you run the app inside Docker Compose, `DB_HOST` should be `db`.
- There is no single checked-in `DB_HOST` value that works for both host-side and containerized app runs without changing the environment Compose sees.
- The current `Database` class hardcodes port `5432`, so changing `DB_PORT` in `.env` will not affect the connection URL.

### Empty or weak RAG results

- Confirm the files are in top-level `documents/`, not `.github/docs/staged-mirrors/`.
- Re-run `python -m scripts.document_processing.auto_ingest_documents`.
- Check whether the query path you changed lives in `search.py` or `retriever.py`; the app uses both.

### Startup confusion

- `start.sh` is container-oriented. It waits for Postgres, truncates `logs/openai_monitor.log`, runs ingestion, and then starts Streamlit.
- For normal host-side development, prefer running the explicit commands above instead of relying on `start.sh`.

### MCP expectations

- Keep contributor docs conservative: no checked-in runnable MCP config exists today.
- `COPILOT_SDK_ALLOW_MCP` is only a future-facing permission gate in the SDK config. Enabling or documenting live MCP usage still requires a real checked-in config and a validated maintainer workflow.

### Claims-fraud issues

- The claims flow expects the local classifier assets under `models/deberta_v3_base_fraud_classifier`.
- Fraud behavior is implemented inside the claims graph, not as a standalone top-level app mode.

## Where to Look Next

### Daily workflow and expectations

- [Development Process](../development-process.md)
- [Repository Structure](../repository-structure.md)
- [Implementation Guides](../implementation-guides.md)
- [Content Index](../CONTENT_INDEX.md)

### Evaluation and release

- [Evaluator Guide](evaluator-guide.md)
- [Quality Gates](../testing/quality-gates.md)
- [Release Governance](../release-governance.md)

### Source-derived detail

For deeper historical implementation notes, use the summary bundles and then the matching live Confluence page from `## Source pages` or its documented page ID only after you have checked the local repo guides first. Treat those sources as supporting material, not as the default developer entry point.
