---
description: "Use when editing ProjectLens repo-guides docs for repository structure, environment setup, development workflow, implementation summaries, developer onboarding, or related discovery surfaces."
name: "Repo-guides development-docs guardrails"
applyTo: ".github/repo-guides/README.md, .github/repo-guides/CONTENT_INDEX.md, .github/repo-guides/repository-structure.md, .github/repo-guides/development-process.md, .github/repo-guides/environment-configurations.md, .github/repo-guides/implementation-guides.md, .github/repo-guides/role-guides/developer-guide.md, .github/copilot-instructions.md, .github/AGENTS.md"
---
# Repo-guides development-docs guardrails

- Verify setup, run, and test commands against the real repo files before documenting them.
- Treat `repository-structure.md`, `environment-configurations.md`, `implementation-guides.md`, `development-process.md`, and the developer guide as a coupled contributor-facing surface when onboarding guidance changes.
- Keep the repo guides focused on current repo behavior, not aspirational architecture or generic Python examples that no longer match the codebase.
- When setup or onboarding order changes, review `.github/repo-guides/README.md` and `.github/repo-guides/CONTENT_INDEX.md` in the same branch.
- Do not present sample implementation snippets as if they are the canonical runtime path unless they are close enough to current code to be trustworthy.
- When a change affects contributor workflow, review `.github/copilot-instructions.md` and `.github/AGENTS.md` so the developer-facing command map stays aligned.
- Use a repo-accuracy checklist before finalizing changes:
  - every command exists
  - every referenced path exists
  - every referenced symbol exists or is labeled illustrative
  - environment variables are only documented as configurable if the current code actually reads them
  - ingestion behavior is described exactly, especially around `documents/` versus raw Confluence staging
