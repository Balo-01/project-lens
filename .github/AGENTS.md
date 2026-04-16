# Repository Guidelines

## Project Structure & Module Organization
`app.py` is the Streamlit entry point; keep page orchestration there and move reusable logic into modules. Use `components/` for UI fragments, `scripts/` for ingestion, vector store, evaluation, and agent workflows, and `utils/` for shared helpers such as logging, prompts, guardrails, and usage tracking. Store app inputs in `documents/` and `data/`, exploratory work in `notebooks/`, and model artifacts in `models/`. Tests currently live in both `tests/` and `utils/usage/tests/`.

## Build, Test, and Development Commands
Create an environment with `python3 -m venv .venv && source .venv/bin/activate`, then install dependencies with `pip install -r requirements.txt`. Run the app locally with `streamlit run app.py --server.port=5001`. Use `docker compose up --build` for the full Streamlit + pgvector stack, and `docker compose down` to stop it. `start.sh` waits for Postgres, clears `logs/openai_monitor.log`, ingests documents, and launches Streamlit.

## Coding Style & Naming Conventions
Follow existing Python style: 4-space indentation, snake_case for files, functions, and variables, and PascalCase for classes such as `DocumentsRepository` and `UsageTracker`. Keep imports grouped at the top, prefer small focused modules, and avoid putting business logic directly in `app.py` or notebooks. No formatter or linter is configured in the repo today, so match the surrounding code and keep docstrings brief and purposeful.

## Testing Guidelines
This repo uses a mixed approach. Run focused unit tests with `python3 -m unittest discover utils/usage/tests`. The scripts in `tests/test.py` and `tests/test_search.py` are integration-style checks; run them from the repository root with commands like `python3 -m tests.test_search`. Many tests depend on `.env` values, OpenAI access, and the Postgres/pgvector service being available, so note those prerequisites in your PR.

## Commit & Pull Request Guidelines
Recent history uses short descriptive subjects, often prefixed with a work item such as `INTTP999-38` or tied to a feature/fix branch. Prefer concise imperative commits that state the behavioral change; avoid vague messages like `small update`. PRs should include a short summary, linked issue or ticket, config or model impacts, and exact validation steps. Add screenshots for Streamlit UI changes.

## Security & Configuration Tips
Keep secrets in `.env` only; never commit API keys. Do not commit generated logs, conversation history, or local model outputs covered by `.gitignore`. Large training or model files should stay out of Git unless explicitly required.
