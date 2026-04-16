# Environment Configurations Guide

This guide covers the environment surfaces that are actually checked into the ProjectLens repo today. It is intentionally conservative: if a variable, command, or deployment step is not wired into the current codebase, it is not documented here as a supported runtime path.

## Runtime Configuration Summary

### Required runtime variables

The current Python runtime reads these variables directly:

```bash
OPENAI_API_KEY=<your_api_key>
DB_HOST=<database_host>
DB_NAME=<database_name>
DB_USER=<database_user>
DB_PASSWORD=<database_password>
```

Notes:

- `scripts/vector_store/database.py` builds the connection URL with a fixed port of `5432`.
- There is no checked-in `.env.example` or `.env.local` template file.
- Create `.env` manually at the repo root when running locally.

### Optional maintainer/evaluator Copilot SDK variables

`config/copilot_sdk.py` also reads these optional variables for the `.github` maintainer/evaluator SDK surface:

```bash
COPILOT_SDK_MODEL=gpt-4.1
COPILOT_SDK_STREAMING=true
COPILOT_SDK_ALLOW_SHELL=false
COPILOT_SDK_ALLOW_WRITE=false
COPILOT_SDK_ALLOW_URL=false
COPILOT_SDK_ALLOW_MCP=false
```

Notes:

- These settings apply to `scripts/copilot_sdk/main.py` and `utils/copilot_sdk/session_runner.py`, not to the Streamlit app runtime.
- `COPILOT_SDK_ALLOW_MCP` exists as a deny-by-default permission flag for future work. It does **not** mean the repo currently ships a runnable MCP configuration.
- Do not document or rely on local editor-specific MCP files as repo-supported environment setup unless they are actually checked in and validated.

### Host-side local development values

If you run Python on your host machine and the database in Docker:

```bash
OPENAI_API_KEY=<your_api_key>
DB_HOST=localhost
DB_NAME=ragdb
DB_USER=raguser
DB_PASSWORD=ragpass
```

### Docker Compose values

If the app runs inside the Compose network:

```bash
OPENAI_API_KEY=<your_api_key>
DB_HOST=db
DB_NAME=ragdb
DB_USER=raguser
DB_PASSWORD=ragpass
```

## Local Development Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Create `.env` manually, then start the database:

```bash
docker compose up -d db
docker compose exec db pg_isready
```

When you need retrieval-backed behavior, ingest documents:

```bash
python -m scripts.document_processing.auto_ingest_documents
```

Then start the app:

```bash
streamlit run app.py --server.port=5001
```

## Docker Configuration

### Checked-in Compose services

`docker-compose.yml` defines two services:

- `streamlit`: builds the app container, mounts `documents/`, `data/`, `logs/`, `out_policies/`, and `models/`
- `db`: runs pgvector-enabled Postgres and initializes from `data/vdb_init.sql`

### What Compose expects

- The Compose stack reads `OPENAI_API_KEY`, `DB_HOST`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` from the environment or `.env`.
- Inside the Compose network, `DB_HOST` should be `db`.
- `start.sh` is the container-oriented startup path. It waits for Postgres, truncates `logs/openai_monitor.log`, runs ingestion, and launches Streamlit.

## Database Setup

### Current bootstrap path

There is no checked-in migration module. The current DB bootstrap path is:

1. create the `db` container
2. let Postgres run `data/vdb_init.sql` on first initialization
3. ingest files through `scripts.document_processing.auto_ingest_documents`

### Current schema

The checked-in schema is a single `documents` table with these fields:

- `id`
- `document_name`
- `content`
- `metadata`
- `embedding`
- `created_at`

This matches `data/vdb_init.sql` and `scripts/vector_store/document.py`.

## File System Configuration

### Repo surfaces that matter for runtime

- `.env`: manually created local secrets and DB settings
- `documents/`: source PDF and TXT files for the current ingestion script
- `data/`: static inputs including DB init SQL and CSV datasets
- `logs/`: runtime log output
- `conversations/`: persisted chat history
- `models/`: local model artifacts
- `out_policies/`: generated policy outputs

### Confluence staging

Raw Confluence exports may live under `tmp/confluence/`, but they are source material, not part of the current checked-in ingestion path unless you manually stage content into `documents/` or expand the ingestion script.

## Production Setup Considerations

The repo does not contain a full production deployment stack beyond the Dockerfile, Compose file, and `start.sh`. Keep production guidance at this level:

- inject secrets through environment variables or a secret manager
- keep Postgres reachable at port `5432`
- ensure writable mounts for `logs/`, `conversations/`, and `out_policies/` if those outputs are needed
- pre-stage or ingest the document corpus before expecting retrieval-backed behavior

Do not assume a checked-in health endpoint, migration pipeline, or full orchestration stack exists.

## Troubleshooting

### Database connection issues

- If Python runs on the host, use `DB_HOST=localhost`.
- If Python runs in the Compose network, use `DB_HOST=db`.
- Confirm the DB is ready with `docker compose exec db pg_isready`.

### Retrieval returns no context

- Confirm files are in top-level `documents/`.
- Re-run `python -m scripts.document_processing.auto_ingest_documents`.
- Remember that `tmp/confluence/` is not scanned automatically by the current ingestion script.

### OpenAI failures

- Confirm `OPENAI_API_KEY` is set in `.env` or the shell environment.
- Re-activate the virtual environment if modules or env values appear missing.

### Startup confusion

- Use explicit local commands during development.
- Reserve `start.sh` for container-style startup, not for general host-side workflows.

## Security Configuration

- Keep secrets in `.env` or the process environment.
- Do not commit API keys, generated logs, conversation history, or local outputs.
- Treat raw Confluence exports as potentially sensitive internal material and keep them in the existing gitignored temp area.
- Preserve the SDK permission-default posture for maintainer tooling: shell, write, URL, and MCP access should remain explicitly opt-in, not assumed-on.

## Accuracy Notes

- This page is `repo-accurate` for the current checked-in local and Docker surfaces.
- Detailed operational runbooks that are not represented in the repo should live in external operational documentation, not here.
