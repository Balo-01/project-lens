# .github Contract

This directory is the repository's GitHub and assistant control plane.

## What belongs here
- GitHub-discovered configuration such as `workflows/`, `ISSUE_TEMPLATE/`, `pull_request_template.md`, and `dependabot.yml`
- Assistant discovery surfaces such as `AGENTS.md`, `copilot-instructions.md`, `agents/`, `prompts/`, `instructions/`, and `skills/`
- Curated contributor/reference docs in `repo-guides/`
- Source-navigation docs in `docs/`, with `docs/README.md` as the landing page and `docs/evaluation-framework/` as the normalized source-derived bundle for bundle indexes, numbered Markdown summaries, and raw Confluence-page mirrors
- Staged assistant/source-navigation mirror files in `.github/docs/staged-mirrors/` only when they support `.github` maintenance flows and are not part of the app-ingested runtime corpus

## What does not belong here
- App-ingested runtime corpus files; keep those in the repo-root `../documents/`
- Raw or generated source exports that are not part of the maintained docs navigation surfaces; keep those in `tmp/`
- OS/editor noise such as `.DS_Store`

## Rules
1. Keep `.github/workflows/` for runnable workflows only.
2. Keep `repo-guides/` aligned with real repo behavior.
3. Keep docs routing explicit and consistent: `repo-guides/` first, `docs/README.md` second, and `docs/evaluation-framework/` third.
4. Prefer linking to existing maintained surfaces in `repo-guides/`, `docs/`, `.github/docs/staged-mirrors/`, the repo-root `../documents/`, or `tmp/` instead of creating new shadow copies under `.github/`.
5. Add GitHub-native control files only with accurate, production-ready values.
