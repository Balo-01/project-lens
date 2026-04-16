# Copilot instructions for this repository

## Repository knowledge base

- Use the documentation surfaces in this order:
  1. `.github/repo-guides/README.md`
  2. `.github/repo-guides/CONTENT_INDEX.md`
  3. the relevant repo-local guide for the task
  4. `.github/repo-guides/learning-materials-and-workshops.md` when the task needs workshop or curriculum context
  5. `.github/docs/README.md`
  6. `.github/docs/evaluation-framework/000-UPLOAD-INDEX.md`
  7. the relevant source-derived bundle under `.github/docs/evaluation-framework/`
  8. the matching live Confluence page from the relevant bundle's `## Source pages` section or documented page ID only when exact source wording or full tables are required
- Treat `.github/repo-guides/` as the default repo-accurate knowledge base.
- Treat `.github/docs/README.md` and `.github/docs/evaluation-framework/` as the source-derived navigation layer.
- Treat `.github/docs/staged-mirrors/` as staged assistant/source-navigation mirrors for `.github` maintenance work, not as the app-ingested runtime corpus.
- Treat the repo-root `documents/` directory as the app-ingested corpus used by retrieval and ingestion flows.
- Do not treat workshop or source-derived bundle pages as repo-executable runtime guidance unless a repo-local guide explicitly adopts that material.
- For testing, evaluation, or GitHub Actions work, start with:
  - `.github/repo-guides/README.md`
  - `.github/repo-guides/testing/quality-gates.md`
  - `.github/repo-guides/testing/automation-roadmap.md`
- These files are the repo-local distillation of the ProjectLens testing material. Prefer them over source-derived material under `.github/docs/` or raw exports staged under `tmp/confluence/` when planning automation.
- Treat `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` as a documentation blueprint/example for workflow-dispatch automation, not as a runnable workflow under `.github/workflows/`.
- For repo-guides maintenance and doc-sync work, use the matching custom agents in `.github/agents/`:
  - `.github/agents/repo-guides-change-surface.agent.md` for read-only impact mapping before editing
  - `.github/agents/repo-guides-navigation-role-guides.agent.md` for README, content index, role-guide, and discoverability updates
  - `.github/agents/repo-guides-evaluation-docs.agent.md` for evaluation-framework, gates, golden-set, and executability documentation
  - `.github/agents/repo-guides-development-docs.agent.md` for setup, repo-structure, workflow, and implementation-summary docs
  - `.github/agents/repo-guides-governance-metrics.agent.md` for performance, thresholds, risk posture, and release-decision docs
- When navigation changes affect repo-guides or source-navigation discovery, keep `.github/repo-guides/README.md`, `.github/repo-guides/CONTENT_INDEX.md`, `.github/docs/README.md`, and this file aligned in the same change.
- For narrow one-shot repo-guides work, use the matching prompts in `.github/prompts/`:
  - `.github/prompts/repo-guides-change-surface-triage.prompt.md`
  - `.github/prompts/repo-guides-doc-sync.prompt.md`
  - `.github/prompts/repo-guides-evaluation-provenance.prompt.md`
  - `.github/prompts/repo-guides-cross-reference-audit.prompt.md`
- When editing repo-guides files directly, respect the matching file-scoped instructions in `.github/instructions/`:
  - `.github/instructions/repo-guides-navigation.instructions.md`
  - `.github/instructions/repo-guides-evaluation.instructions.md`
  - `.github/instructions/repo-guides-development.instructions.md`

## Setup, run, and test commands

- Run commands from the repository root.
- Create a virtual environment and install dependencies before running Python commands:
  - `python3 -m venv .venv && source .venv/bin/activate`
  - `python3 -m pip install -r requirements.txt`
- Populate `.env` with `OPENAI_API_KEY`, `DB_HOST`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`. The README examples use `DB_HOST=db`, `DB_NAME=ragdb`, `DB_USER=raguser`, and `DB_PASSWORD=ragpass` for Docker Compose; host-side local Python usually needs `DB_HOST=localhost`.
- Run the Streamlit app locally:
  - `streamlit run app.py --server.port=5001`
  - Basic chat needs `OPENAI_API_KEY`; RAG and Agentic flows also need Postgres/pgvector plus ingested documents.
- Run the full Streamlit + Postgres/pgvector stack:
  - `docker compose up --build`
  - `docker compose up`
  - `docker compose down`
  - The Docker stack exposes Streamlit on `5001` and Postgres on `5432`.
- `./start.sh` is the container-oriented startup sequence. It waits for Postgres, truncates `logs/openai_monitor.log`, runs `python -m scripts.document_processing.auto_ingest_documents`, then launches Streamlit. Do not assume it is a general host-side dev script; it expects `psql` and the DB env vars to be available.
- Run standalone ingestion inside the repo virtualenv because it imports project dependencies such as `openai`:
  - `test -d .venv || python3 -m venv .venv`
  - `source .venv/bin/activate`
  - `python3 -m pip install -r requirements.txt`
  - `python3 -m scripts.document_processing.auto_ingest_documents`
  - It scans only top-level repo-root `documents/*.pdf` and `documents/*.txt`.
- The repository does not currently include a checked-in Confluence exporter script. If you stage new source exports, keep them under `tmp/confluence/`.
  - For internal Confluence instances that fail with `SSL: CERTIFICATE_VERIFY_FAILED`, prefer `--ca-bundle /path/to/internal-ca.pem` or `CONFLUENCE_CA_BUNDLE=/path/to/internal-ca.pem`.
  - Treat `--insecure` as a last resort for trusted internal environments only, and never print or commit token/cookie values.
- Run the lightweight unit tests:
  - `python3 -m unittest discover utils/usage/tests`
  - Single module: `python3 -m unittest utils.usage.tests.test_usage_calculator`
  - Single test: `python3 -m unittest utils.usage.tests.test_usage_calculator.TestUsageCalculator.test_count_tokens_input_basic`
- The `tests/` directory contains integration/smoke scripts rather than a pytest suite:
  - `python3 -m tests.test`
  - `python3 -m tests.test_search`
  - They call OpenAI, expect DB access, and can write/query DB data.
- Run the RAG evaluation CLI with:
  - `python3 -m scripts.RAG_eval.rag_eval --data_path <path-to-jsonl> --persona policyholder`
  - It reuses the repo retrieval stack, so it needs the same app dependencies, OpenAI access, and DB-backed corpus availability.

## High-level architecture

- `app.py` is the Streamlit entrypoint and owns the UI/session-state orchestration. It initializes models, restores conversation history, builds the active system prompt, dispatches user input, and renders supporting references and logs.
- Persona mainly affects greeting, labels, and tone. The standard chat flows still build from a shared generic insurance persona prompt, while travel-policy flows add extra persona-specific phrasing.
- The repo has two runtime axes:
  - UI mode in `app.py`: `Basic`, `RAG`, or `Agentic`
  - Backend chat mode in `config/config.py`: `ModelConfig.OPTION` can be `VANILLA` or `LANGCHAIN`
- In practice:
  - `Basic`: domain-check the question, then answer with the normal chat stack.
  - `RAG`: call `retrieve_context(...)`, build a prompt with retrieved chunks, then answer and optionally render supporting references.
  - `Agentic`: route through `scripts/langgraph/main_agent.py`, where the supervisor can send work to a small-talk path, retrieval-backed insurance/policy answers, the travel claims subgraph, the travel policy creation subgraph, or a clarification loop. When retrieval is empty, the agent can fall back to open-domain insurance answers without references.
- A policy-enriched prompt is built during session initialization from `utils/prompt_utils.py` plus `utils.policy_setup.policy_prompt_builder(...)`, which reads `data/projectlens_master_expanded.pdf`. Do not assume every live answer path re-attaches that PDF-derived policy text.
- Storage uses Postgres + pgvector, but the active retriever does not rely only on a DB-native vector query. `scripts/vector_store/retriever.py` depends on `st.session_state`, runs NER masking, does cosine and exact search, merges scores, reranks with an LLM, and may rewrite the query before returning chunks.
- `query_similar_data()` exists in `scripts/vector_store/document_repository.py`, but it is not the main live retrieval path used by the app.
- The repo-root `documents/` directory remains the primary source folder for the current ingestion path. `scripts/document_processing/auto_ingest_documents.py` syncs only top-level PDF and TXT files from that folder. Sync is filename-based, does not recurse, and does not detect in-place edits when the filename stays the same.
- `.github/docs/staged-mirrors/` is a staged assistant/source-navigation mirror surface for docs maintenance; it does not affect retrieval or app ingestion.
- Confluence source exports belong under `tmp/confluence/`. Treat them as source material by default; they do not affect retrieval until you stage content into the repo-root `documents/` directory or expand the ingestion script. If you restore an exporter, prefer `--ca-bundle <path>` or `CONFLUENCE_CA_BUNDLE=<path>` for internal custom-CA deployments and treat `--insecure` as a last-resort internal fallback.
- Guardrails are a real subsystem boundary. Input/output rails are used in the main app flow, the LangGraph supervisor flow, and the travel policy and travel claims agents.
- Persistence is split across two mechanisms:
  - `conversations/*.json` stores durable chat history via `scripts/backend.py` and `utils/message_history/`
  - LangGraph checkpoint state uses `MemorySaver`, so it is in-memory only and is lost on process restart
- `scripts/RAG_eval/rag_eval.py` reuses retrieval plus persona/tone setup, but it does not mirror the full live prompt stack exactly.

## Repository-specific conventions

- Keep `app.py` focused on Streamlit orchestration. Put reusable UI in `components/`, retrieval/agent/data workflows in `scripts/`, and shared helpers in `utils/`.
- Follow the existing Python style: 4-space indentation, snake_case for files/functions/variables, PascalCase for classes, and short purposeful docstrings. There is no formatter or lint config in the repo today, so match the surrounding code instead of assuming Black/ruff/pytest conventions.
- Do not hardcode persona, tone, or domain instructions inline. Reuse the enums/constants in `utils/prompt_utils.py` and build prompts through `generate_system_prompt(...)`.
- If you change any answer path that should show references in the UI, preserve the chunk structure expected by `components/coverage_answer.py`: `content`, `document_source`, `chunk_id`, `chunk_metadata.page`, and scores such as `cosine_score` / `ensemble_score`. `coverage_answer.py` only renders references with a usable `cosine_score` of at least `0.30`. For LangGraph outputs, reuse `_pack_chunk()` / `_pack_chunks()` in `scripts/langgraph/main_agent.py`.
- Treat `st.session_state` as part of the app contract. New features usually need explicit initialization and rerun-safe handling alongside keys such as `mode_locked`, `rag_ready`, `pending_interrupt`, `lg_graph`, `last_context`, and `skip_references`.
- Do not assume the chat mode can be changed mid-conversation. The app locks the selected mode after the first user message; mode changes are handled by starting a new conversation.
- Preserve the OpenAI monitoring hook when changing model setup. Request tracing is enabled by `utils.openai_monitor.instrument_openai_client()`, and parts of the app assume that monitoring/logging side effect remains active.
- When working on retrieval or ingestion, keep the repo-root `documents/` folder and database synchronization behavior aligned. The startup path and container startup both expect the DB corpus to be refreshed through `scripts.document_processing.auto_ingest_documents`.
- Treat the scripts in `tests/` as environment-dependent checks. They rely on the same OpenAI and database setup as the application, while the `utils/usage/tests/` suite is the lightweight unit-test area.
- Repo history tends to use short imperative subjects, often with a ticket prefix. For PRs, include linked issue/ticket context, config or model impact, exact validation steps, and screenshots for Streamlit UI changes.
- Keep secrets in `.env`, and do not commit generated logs, conversation-history files, local model outputs, or large model/training artifacts.
