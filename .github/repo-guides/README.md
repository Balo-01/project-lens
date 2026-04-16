# Repo Guides

This folder holds repository-local guidance distilled from the ProjectLens source set. Use the local Markdown docs here as the default starting point for repo-accurate setup, runtime behavior, evaluation workflow, and contributor guidance.

When you need source-derived background or workshop history, use `.github/docs/` as the second layer in this order: start with [`../docs/README.md`](../docs/README.md), then the normalized bundle index at [`../docs/evaluation-framework/000-UPLOAD-INDEX.md`](../docs/evaluation-framework/000-UPLOAD-INDEX.md), then the relevant source-derived file in [`../docs/evaluation-framework/`](../docs/evaluation-framework/), and only then open the live Confluence page from that bundle's `## Source pages` section or by its documented page ID.

## Quick Start

### New to the project?

Start here, in this order:

1. [Content Index](CONTENT_INDEX.md) for navigation by role and task
2. [Developer Guide](role-guides/developer-guide.md) for repo-accurate setup and day-to-day workflow
3. [Repository Structure](repository-structure.md) for the current runtime module map
4. [Environment Configurations](environment-configurations.md) for host-side and Docker setup details

### Working on evaluation and testing?

Read these in order:

1. [Evaluation Framework](evaluation-framework.md)
2. [Golden Sets and Evidence Model](testing/golden-sets-and-evidence.md)
3. [Quality Gates](testing/quality-gates.md)
4. [Test Data Access](test-data-access.md)
5. [Automation Roadmap](testing/automation-roadmap.md)
6. [Performance Analysis](performance-analysis.md) and [Release Governance](release-governance.md) when you need current status and go/no-go framing

### Need learning or workshop context from the source set?

Read these in order:

1. [Learning Materials and Workshops](learning-materials-and-workshops.md)
2. [Docs source navigation](../docs/README.md)
3. [Evaluation-framework bundle index](../docs/evaluation-framework/000-UPLOAD-INDEX.md)
4. The relevant `20-31` source-derived bundle file in [`../docs/evaluation-framework/`](../docs/evaluation-framework/)
5. The matching live Confluence page from the bundle's `## Source pages` section or documented page ID when you need exact wording or full tables

These learning and workshop pages are source-derived orientation material. They are not repo-executable runtime guidance.

## Focused Documentation

### Developer-facing docs

- [Developer Guide](role-guides/developer-guide.md): repo-accurate local setup, runtime entry points, and validation commands
- [Repository Structure](repository-structure.md): current code layout and runtime flow map
- [Environment Configurations](environment-configurations.md): checked-in env vars, Docker surfaces, DB bootstrap, and troubleshooting
- [Implementation Guide Summaries](implementation-guides.md): current runtime summary with explicit provenance labels for repo-accurate, partial, and source-derived areas
- [Development Process](development-process.md): working agreements, DoR/DoD, and delivery expectations

### Evaluation docs

- [Evaluation Framework](evaluation-framework.md)
- [Golden Sets and Evidence Model](testing/golden-sets-and-evidence.md)
- [Quality Gates](testing/quality-gates.md)
- [Test Data Access](test-data-access.md)
- [Automation Roadmap](testing/automation-roadmap.md)

### Source-derived learning and workshops

- [Learning Materials and Workshops](learning-materials-and-workshops.md): repo-guides landing page for the `20-31` learning/workshop bundle family, with explicit source-derived caveats
- [Docs source navigation](../docs/README.md): explains how `repo-guides/`, `.github/docs/`, and `.github/docs/staged-mirrors/` fit together
- [Evaluation-framework bundle index](../docs/evaluation-framework/000-UPLOAD-INDEX.md): file-by-file map for the numbered source-derived bundle families

### Repo-wide contributor guidance

- [Repository Guidelines](../AGENTS.md)
- [Copilot Instructions](../copilot-instructions.md)

## AI Maintenance Agents

Use these custom agents when the task is specifically about maintaining the repo guides rather than changing product code:

- [Repo Guides Change Surface Map](../agents/repo-guides-change-surface.agent.md)
- [Repo Guides Navigation & Role Guides](../agents/repo-guides-navigation-role-guides.agent.md)
- [Repo Guides Evaluation Docs](../agents/repo-guides-evaluation-docs.agent.md)
- [Repo Guides Development Docs](../agents/repo-guides-development-docs.agent.md)
- [Repo Guides Governance & Metrics](../agents/repo-guides-governance-metrics.agent.md)

## AI Maintenance Prompts

Use these narrower prompts when you need focused output instead of a broader agent workflow:

- [Repo Guides Change Surface Triage](../prompts/repo-guides-change-surface-triage.prompt.md)
- [Repo Guides Doc Sync](../prompts/repo-guides-doc-sync.prompt.md)
- [Repo Guides Evaluation Provenance](../prompts/repo-guides-evaluation-provenance.prompt.md)
- [Repo Guides Cross-Reference Audit](../prompts/repo-guides-cross-reference-audit.prompt.md)

## File-Scoped Instructions

These custom instructions apply when editing the matching repo-guides surfaces:

- [Repo-guides navigation guardrails](../instructions/repo-guides-navigation.instructions.md)
- [Repo-guides evaluation guardrails](../instructions/repo-guides-evaluation.instructions.md)
- [Repo-guides development-docs guardrails](../instructions/repo-guides-development.instructions.md)

## Related Content

### Source-navigation and backing material

Use these after the distilled docs above when you need original wording, detailed tables, or historical traceability:

- [Docs source navigation](../docs/README.md)
- [Evaluation-framework bundle index](../docs/evaluation-framework/000-UPLOAD-INDEX.md)
- [`../docs/evaluation-framework/`](../docs/evaluation-framework/) for the normalized source-derived bundle, including the `20-31` learning/workshop family
- The matching live Confluence page from the relevant bundle's `## Source pages` section or documented page ID for exact source wording and full tables

The evaluation-framework bundle is a source-navigation layer, not a replacement for the local repo guides. The learning and workshop summaries remain historical/reference material rather than runtime instructions.

### Navigation surfaces and staged mirrors

- `repo-guides/` is the default, repo-accurate contributor surface.
- `.github/docs/` is the source-navigation layer for source-derived summaries and live Confluence lookup paths.
- [`.github/docs/staged-mirrors/`](../docs/staged-mirrors/) holds staged assistant/source-navigation mirrors; it is not the app-ingested corpus.
- The app-ingested corpus still lives in the repo-root `documents/` directory (`../../documents/` from here).

### Live source references

Use the source mirrors and summaries first. Go to the original source pages only when you need the live page context:

- **AI Development and Evaluation - ProjectLens** (Confluence page `712933706`)
- **Testing Methodologies** (Confluence page `713916777`)
- **Whole Project Metrics** (Confluence page `738886005`)
- **06 Golden Set** (Confluence page `828473687`) and related golden-set pages

### Implementation history

For deeper historical implementation walk-throughs, search the source mirrors after checking the local docs first:

- "chatbot"
- "rag" or "retrieval"
- "classifier"
- "agent" or "langgraph"

## Current Focus Areas

The current emphasis is still application testing and evaluation. The contributor-facing development docs in this folder are intended to stay tightly aligned with current repo behavior rather than acting as generic summaries of historical approaches.

### Working well

- evaluation methodology and quality gates
- repo-local onboarding and developer setup guidance
- repository navigation and repo-guides maintenance routing

### Still needs deeper distillation

- production and deployment runbooks
- source-derived classifier training and benchmark detail
- source-derived agent workflow walkthroughs beyond the live runtime map

## Contributing

When updating the repo guides:

1. Check whether the content belongs in local distilled docs or should remain source-derived.
2. Update cross-references and the [Content Index](CONTENT_INDEX.md) when navigation changes.
3. Keep the routing order explicit and consistent: `repo-guides/` first, `docs/README.md` second, `docs/evaluation-framework/` third, and live Confluence pages only when the local docs and source-derived bundles stop short.
4. Verify every command, file path, and symbol against the repo before documenting it.
5. For broad or cross-cutting updates, start with the [Repo Guides Change Surface Map](../agents/repo-guides-change-surface.agent.md) agent.
6. For narrow tasks, prefer the matching prompt and applicable file-scoped instruction.

For questions about the repo guides or to suggest improvements, contact the QA Lead or an AI Tech Lead through the usual project channels.
