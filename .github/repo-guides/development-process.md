# Development Process Guide

This guide describes the practical development workflow for the current ProjectLens repo.

It is intentionally narrower than the project-history material. Use the code and checked-in docs as the default source of truth, and use the summary bundles for provenance and team-process framing only.

## What This Guide Covers

This page focuses on:

- how to start work in the current repo
- what to validate before calling a change done
- how documentation maintenance should track code changes
- which parts of the older team process are still useful as source-derived checklists

For historical workflow framing, see [02-dev-overview-workflow](../docs/evaluation-framework/02-dev-overview-workflow.md).

## Practical Development Loop

### 1. Confirm the active source of truth

Before you change code or docs:

1. verify the current behavior in the repo,
2. identify the real entrypoints involved,
3. only then use summary bundles for historical framing or provenance.

For example:

- chat/session work starts in `app.py`, `scripts/backend.py`, and `utils/chat_utils.py`
- RAG work starts in `scripts/document_processing/` and `scripts/vector_store/`
- agentic work starts in `app.py` and `scripts/langgraph/main_agent.py`
- fraud/claims work also touches `utils/fraud_classifier.py` and `scripts/langgraph/travel_claims_agent/`

### 2. Get the local runtime into a usable state

The repo’s current local flow is:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Then create `.env` **before** you run either host-side Python or Docker Compose, because both flows read the same environment names:

```bash
OPENAI_API_KEY=<your_api_key>
DB_HOST=localhost
DB_NAME=ragdb
DB_USER=raguser
DB_PASSWORD=ragpass
```

Use `DB_HOST=localhost` for host-side Python execution against the Dockerized database.

For the full Compose app flow, the `streamlit` container must instead receive `DB_HOST=db`. There is no checked-in split env-file setup or Compose-only override in this repo, so a single `DB_HOST` value does **not** work unchanged for both host and container runs.

After `.env` is in place for the run style you want, start the database if needed:

```bash
docker compose up -d db
docker compose exec db pg_isready
```

### 3. Run only the paths needed for your change

Typical commands:

```bash
python -m scripts.document_processing.auto_ingest_documents
streamlit run app.py --server.port=5001
python3 -m unittest discover utils/usage/tests
```

Use heavier or more stateful paths only when relevant:

```bash
python3 -m tests.test
python3 -m tests.test_search
python3 -m scripts.RAG_eval.rag_eval --data_path scripts/RAG_eval/insurance_questions.jsonl --persona policyholder
```

### 4. Update the coupled docs when behavior changes

If your change affects runtime shape, setup, or contributor navigation, update the related repo guides together:

- [Repository Structure](repository-structure.md)
- [Implementation Guides](implementation-guides.md)
- [Developer Guide](role-guides/developer-guide.md)

If the change is mostly historical context or provenance, keep it explicitly labeled as `source-derived`.

## Area-Based Validation Expectations

Choose validation based on what changed, not by habit.

### Prompting, persona, or guardrail changes

Expected checks:

- run the fast unit baseline if it still applies
- manually test the Streamlit flow in `Basic` mode
- verify persona selection, persona switching, and blocked-input behavior still make sense

Relevant files usually include:

- `utils/prompt_utils.py`
- `utils/prompt_router.py`
- `utils/persona_change_checker.py`
- `utils/tone_checker.py`
- `utils/guardrails_utils.py`
- `app.py`

### Retrieval or document-ingestion changes

Expected checks:

- ensure the DB is running
- run ingestion against the current `documents/` folder
- manually test at least one `RAG` conversation
- run the RAG evaluator only when the retrieval change is material enough to justify it

Relevant files usually include:

- `scripts/document_processing/auto_ingest_documents.py`
- `scripts/document_processing/embedding_documents.py`
- `scripts/vector_store/search.py`
- `scripts/vector_store/retriever.py`
- `scripts/vector_store/document_repository.py`

### Agentic or travel-workflow changes

Expected checks:

- manually test the relevant `Agentic` conversation path in Streamlit
- confirm interrupt/resume still works if you touched clarification handling
- confirm generated outputs still land in the expected directories (`out_policies/`, `data/claims/`) when those flows are involved
- only require DB setup plus ingested `documents/` when the changed branch is retrieval-backed (`insurance`, `policy`, or claim steps that call retrieval); `basic` and `policy_create` do not share that prerequisite

Relevant files usually include:

- `scripts/langgraph/main_agent.py`
- `scripts/langgraph/travel_policy_agent/`
- `scripts/langgraph/travel_claims_agent/`
- `utils/fraud_classifier.py`
- `utils/fraud_routing.py`

### Documentation-only changes

Expected checks:

- verify every referenced command, symbol, and path against the repo
- verify relative links in the docs you touched
- keep repo-accurate claims and source-derived claims clearly separated

## Source-Derived Ready/Done Checklists

The project-history workflow material still gives useful contributor expectations, but treat it as `source-derived` rather than as an enforced automated policy.

### Ready for implementation

A task is ready when:

- the business need or developer problem is clear,
- the affected repo surface is known,
- acceptance criteria are specific enough to validate,
- external blockers are identified,
- and the likely validation path is understood.

### Done for this repo

For ProjectLens, a change is usually done when:

- the code or docs match the current repo behavior,
- relevant local validation was run or consciously deferred,
- manual UI checks were done for affected chat/RAG/agent flows,
- contributor docs were updated if setup, structure, or workflow changed,
- and the remaining risk is stated clearly in the handoff.

The historical workflow summary also mentions strong review discipline and peer approval expectations; keep those as team-process guidance, but do not invent a formal branch strategy or CI rule that the repo does not currently define.

## Known Limits of the Current Repo Workflow

- There is no checked-in migration framework beyond the DB bootstrap SQL mounted by Compose.
- `tests/test.py` and `tests/test_search.py` are exploratory, environment-dependent scripts and can mutate DB state.
- `scripts/chatbot_eval/` contains evaluation assets, but it is not documented here as a full repo-standard evaluation runner.
- Containerization is oriented around local development, not full deployment governance.

## Common Workflow Pitfalls

### Treating source history as current API truth

Fix: verify symbols and commands in the repo first, then use the summary bundles for context.

### Updating one guide but not the related onboarding docs

Fix: if runtime shape or contributor workflow changes, review the structure, implementation, and developer guides together.

### Overstating the test harness

Fix: call `utils/usage/tests/` the fast baseline, and label `tests/` scripts as exploratory unless the repo grows a stronger standardized harness.

## Quick Reference

### Fast baseline

```bash
python3 -m unittest discover utils/usage/tests
```

### Host-side app run

```bash
## first ensure .env resolves DB_HOST=localhost
docker compose up -d db
python -m scripts.document_processing.auto_ingest_documents
streamlit run app.py --server.port=5001
```

### Container-oriented app run

```bash
## first ensure the env visible to Compose resolves DB_HOST=db
docker compose up --build
```

This uses `Dockerfile` + `start.sh`, so the app container waits for Postgres, ingests top-level `documents/`, and then starts Streamlit. Conversation JSON history is still written under `conversations/`, but Compose does not mount that directory, so that history remains inside the running container and is lost if the container is recreated.

## Related Guides

- [Developer Guide](role-guides/developer-guide.md)
- [Repository Structure](repository-structure.md)
- [Implementation Guides](implementation-guides.md)
