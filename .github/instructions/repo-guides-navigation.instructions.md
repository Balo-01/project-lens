---
description: "Use when editing ProjectLens repo-guides navigation, onboarding order, content indexes, role guides, docs source-navigation routing, or AI-maintenance discovery surfaces."
name: "Repo-guides navigation guardrails"
applyTo: ".github/repo-guides/README.md, .github/repo-guides/CONTENT_INDEX.md, .github/repo-guides/role-guides/**, .github/docs/README.md, .github/copilot-instructions.md"
---
# Repo-guides navigation guardrails

- Treat `.github/repo-guides/README.md`, `.github/repo-guides/CONTENT_INDEX.md`, the role guides, `.github/docs/README.md`, and `.github/copilot-instructions.md` as one discoverability surface when onboarding order or maintenance routing changes.
- Keep the quick-start order consistent across the navigation docs unless a task explicitly changes the rationale.
- Keep the routing contract explicit: humans start in `.github/repo-guides/`, source-derived navigation lives under `.github/docs/README.md` then `.github/docs/evaluation-framework/`, and live Confluence pages reached by documented page ID are the last resort.
- Prefer local repo-guides docs over direct live Confluence lookups as the default entry point.
- Keep `.github/docs/staged-mirrors/` distinct from the repo-root `documents/`; the `.github` copies are staged assistant/source-navigation mirrors, not the app-ingested corpus.
- Treat `.github/repo-guides/automation/rag-evaluation.workflow_dispatch.example.yml` as a blueprint/example, not as a runnable workflow under `.github/workflows/`.
- When you add or remove a major doc, agent, skill, prompt, or instruction that contributors should discover, update both the repo-guides README and `CONTENT_INDEX.md` in the same branch.
- When navigation changes affect AI-assisted maintenance, update the relevant customization references in `.github/copilot-instructions.md`.
- Do not point contributors at skills, agents, prompts, instructions, scripts, or docs that do not exist in the repo.
