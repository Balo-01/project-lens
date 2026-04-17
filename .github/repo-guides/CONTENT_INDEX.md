# ProjectLens Repo Guides Content Index

## Quick Navigation

Discoverability order across the human-facing docs is: [Repo Guides README](README.md), then this index, then the relevant local repo guide or topical page. Use [Docs Source Navigation](../docs/README.md) only when you need source-derived background, then the normalized bundle index at [`.github/docs/evaluation-framework/000-UPLOAD-INDEX.md`](../docs/evaluation-framework/000-UPLOAD-INDEX.md), then the relevant bundle file in [`../docs/evaluation-framework/`](../docs/evaluation-framework/), and finally the matching live Confluence page from that bundle's `## Source pages` section or documented page ID when exact source wording matters.

### Start Here for Evaluation Work

Follow this order for evaluation and testing work. The local Markdown docs below are the default entry point; live Confluence pages are supporting source material only.

1. [Evaluation Framework](evaluation-framework.md)
2. [Golden Sets and Evidence Model](testing/golden-sets-and-evidence.md)
3. [Quality Gates](testing/quality-gates.md)
4. [Test Data Access](test-data-access.md)
5. [Automation Roadmap](testing/automation-roadmap.md)
6. [Performance Analysis](performance-analysis.md)
7. [Release Governance](release-governance.md)

### Start Here for Learning and Workshop Context

Use this order when you need curriculum history, workshop intent, or source-derived QA training material rather than repo-executable instructions.

1. [Learning Materials and Workshops](learning-materials-and-workshops.md)
2. [Docs Source Navigation](../docs/README.md)
3. [Evaluation-framework Bundle Index](../docs/evaluation-framework/000-UPLOAD-INDEX.md)
4. The relevant learning/workshop source-derived bundle under [`../docs/evaluation-framework/`](../docs/evaluation-framework/)
5. The matching live Confluence page from the bundle's `## Source pages` section or documented page ID if you need exact source wording or full tables

### Getting Started

If you arrived here directly, the shared onboarding flow is [Repo Guides README](README.md) -> this index -> the matching role or topic guide below.

- New to ProjectLens? Continue with [Developer Guide](role-guides/developer-guide.md)
- Need the runtime map? Read [Repository Structure](repository-structure.md)
- Need setup details? Read [Environment Configurations](environment-configurations.md)
- Need source-derived learning or workshop context? Read [Learning Materials and Workshops](learning-materials-and-workshops.md), then [Docs Source Navigation](../docs/README.md)
- Need architecture context? Read [Copilot Instructions](../copilot-instructions.md)
- Updating the repo guides? Use the custom agents under [`../agents/`](../agents/) or the focused prompts under [`../prompts/`](../prompts/)

### Development

- [Developer Guide](role-guides/developer-guide.md): repo-accurate setup, run flow, and validation commands
- [Repository Structure](repository-structure.md): current code layout and runtime flow map
- [Environment Configurations](environment-configurations.md): checked-in env vars, Docker setup, DB bootstrap, and troubleshooting
- [Implementation Guide Summaries](implementation-guides.md): current runtime summary with provenance labels
- [Development Process](development-process.md): working agreements and delivery expectations
- [Repository Guidelines](../AGENTS.md#build-test-and-development-commands): repo-wide build and development commands

### Operations

- [Environment Configurations](environment-configurations.md#docker-configuration)
- [Environment Configurations](environment-configurations.md#production-setup-considerations)
- [Environment Configurations](environment-configurations.md#security-configuration)
- [Environment Configurations](environment-configurations.md#troubleshooting)

## Role-Based Guides

The role lists below assume you already used the common front door: [Repo Guides README](README.md) -> this index -> the role-specific guide.

### For Developers

1. [Developer Guide](role-guides/developer-guide.md)
2. [Environment Configurations](environment-configurations.md#local-development-setup)
3. [Repository Structure](repository-structure.md)
4. [Implementation Guide Summaries](implementation-guides.md)
5. [Development Process](development-process.md)
6. [Copilot Instructions](../copilot-instructions.md#high-level-architecture)
7. [Repository Guidelines](../AGENTS.md#coding-style--naming-conventions)

### For Evaluators

1. [Evaluation Framework](evaluation-framework.md)
2. [Golden Sets and Evidence Model](testing/golden-sets-and-evidence.md)
3. [Quality Gates](testing/quality-gates.md)
4. [Test Data Access](test-data-access.md)
5. [Automation Roadmap](testing/automation-roadmap.md)
6. [Performance Analysis](performance-analysis.md)
7. [Release Governance](release-governance.md)
8. Use [Docs Source Navigation](../docs/README.md), then [`../docs/evaluation-framework/000-UPLOAD-INDEX.md`](../docs/evaluation-framework/000-UPLOAD-INDEX.md), then the relevant source-derived bundle only when you need historical tables, workshop provenance, or source wording after the local docs

### For New Team Members

1. [Developer Guide](role-guides/developer-guide.md)
2. [Repository Structure](repository-structure.md)
3. [Environment Configurations](environment-configurations.md)
4. [Development Process](development-process.md)
5. [Learning Materials and Workshops](learning-materials-and-workshops.md) for source-derived training context
6. [Evaluator Guide](role-guides/evaluator-guide.md) if your work is evaluation-heavy
7. Use [Docs Source Navigation](../docs/README.md), then [`../docs/evaluation-framework/000-UPLOAD-INDEX.md`](../docs/evaluation-framework/000-UPLOAD-INDEX.md), then the relevant source-derived bundle for historical detail after the local docs

### For Operations and DevOps

1. [Environment Configurations](environment-configurations.md#docker-configuration)
2. [Environment Configurations](environment-configurations.md#production-setup-considerations)
3. [Environment Configurations](environment-configurations.md#security-configuration)
4. [Environment Configurations](environment-configurations.md#troubleshooting)
5. [Release Governance](release-governance.md) for go/no-go framing

## Content by Topic

### Project Management

- [Development Process](development-process.md)
- **Project Scope and Description** (Confluence page `713916771`)
- **Definition of Ready / Definition of Done** (Confluence page `721815184`)

### Development and Runtime

- [Developer Guide](role-guides/developer-guide.md)
- [Repository Structure](repository-structure.md)
- [Environment Configurations](environment-configurations.md)
- [Implementation Guide Summaries](implementation-guides.md)
- **Build Chatbot App in Streamlit** (Confluence page `725451244`)
- **Implement Database and Vector Store Functions** (Confluence page `757399706`)
- **Train the Classifier for Fraud Classification Model** (Confluence page `796492319`)
- **General Insurance Agent via LangGraph** (Confluence page `794067481`)

### Testing and Quality

- [Evaluation Framework](evaluation-framework.md)
- [Golden Sets and Evidence Model](testing/golden-sets-and-evidence.md)
- [Quality Gates](testing/quality-gates.md)
- [Test Data Access](test-data-access.md)
- [Automation Roadmap](testing/automation-roadmap.md)
- [Performance Analysis](performance-analysis.md)
- [Release Governance](release-governance.md)
- [Docs Source Navigation](../docs/README.md) when you need historical evaluation context after the local docs
- **Testing Methodologies** (Confluence page `713916777`)
- **06 Golden Set** (Confluence page `828473687`)

### Learning and Workshops

- [Learning Materials and Workshops](learning-materials-and-workshops.md)
- [Docs Source Navigation](../docs/README.md)
- [Evaluation-framework Bundle Index](../docs/evaluation-framework/000-UPLOAD-INDEX.md)
- [Learning materials: foundations](../docs/evaluation-framework/20-learning-materials-foundations.md)
- [Learning materials: advanced modules](../docs/evaluation-framework/21-learning-materials-advanced.md)
- [Presentation and workshop bundles 22-31](../docs/evaluation-framework/22-presentations-overview-session-00-01.md) onward for session-by-session source-derived context

### Navigation Surfaces

- `repo-guides/`: default repo-accurate contributor docs
- `.github/docs/`: source-navigation map plus the normalized `evaluation-framework/` bundle
- [`.github/docs/staged-mirrors/`](../docs/staged-mirrors/): staged assistant/source-navigation mirrors inside `.github`, not the app-ingested corpus
- repo-root `documents/` (`../../documents/` from here): app-ingested corpus for runtime and retrieval workflows

### Infrastructure

- `docker-compose.yml`
- `data/vdb_init.sql`
- `start.sh`
- **Vector DB Setup with Docker** (Confluence page `757399579`)
- **Containerize the Streamlit Chatbot App** (Confluence page `745439363`)

## Current Status Summary

### Working Well

- evaluation docs and quality gates
- repo-local developer onboarding and setup guidance
- repository navigation and maintenance routing

### Needs Improvement

- deeper deployment runbooks
- classifier training detail beyond current repo surfaces
- agent workflow detail beyond the live runtime map

### Critical Gaps

- production orchestration documentation beyond the checked-in Docker surfaces
- advanced troubleshooting playbooks for higher environments

## Source-derived Summaries and Live Confluence References

For local work, start with the distilled docs above. When you need historical context, use the docs surfaces in this order: [Learning Materials and Workshops](learning-materials-and-workshops.md) or another relevant repo guide, then [Docs Source Navigation](../docs/README.md), then [Evaluation-framework Bundle Index](../docs/evaluation-framework/000-UPLOAD-INDEX.md), then the relevant source-derived bundle in [`../docs/evaluation-framework/`](../docs/evaluation-framework/), and only then the matching live Confluence page from that bundle's `## Source pages` section or documented page ID. Use live Confluence references only when the repo-local source navigation stops short.

### Evaluation Source Pages

- **AI Development and Evaluation - ProjectLens** (Confluence page `712933706`)
- **Whole Project Metrics** (Confluence page `738886005`)
- **Testing Methodologies** (Confluence page `713916777`)
- **06 Golden Set** (Confluence page `828473687`) and related pages

### Implementation Source Pages

- Search for "chatbot"
- Search for "rag" and "retrieval"
- Search for "classifier"
- Search for "agent" and "langgraph"

## How to Find Information

### By Role

1. Developer: Developer Guide -> Environment -> Repository Structure -> Implementation summaries
2. Evaluator: Evaluation Framework -> Golden Sets -> Quality Gates -> Test Data Access -> Automation Roadmap
3. Operations: Environment -> Security -> Troubleshooting -> Release framing
4. New member: Developer Guide -> Repository Structure -> Development Process -> Learning Materials and Workshops -> role-specific guide

### By Task

1. Setup: Developer Guide -> Environment Configurations
2. Development: Repository Structure -> Implementation summaries -> Copilot Instructions
3. Testing: Evaluation Framework -> Quality Gates -> Test Data Access -> Automation Roadmap
4. Learning/workshops: Learning Materials and Workshops -> Docs Source Navigation -> evaluation-framework bundle index -> relevant source-derived bundle -> live Confluence page by documented page ID if needed
5. Troubleshooting: Environment Configurations -> relevant code -> source mirrors only if local docs stop short
6. Repo-guides maintenance: change-surface agent for broad work, then specialist agent or prompt

## Contributing to the Repo Guides

### Adding New Content

1. Decide whether it belongs in local distilled docs or should remain source-derived.
2. Follow the existing file structure and naming conventions.
3. Add cross-references to related content.
4. Update this index when navigation changes.
5. Use [Repo Guides Change Surface Map](../agents/repo-guides-change-surface.agent.md) first when the update spans multiple repo-guides surfaces.
6. Check the matching instruction file in [`../instructions/`](../instructions/) before editing development, evaluation, or navigation docs.

### Updating Existing Content

1. Verify commands, paths, and symbols against the repo.
2. Maintain consistent formatting and provenance language.
3. Update related cross-references in the same branch.
4. Refresh this index if the routing changed.

---

*Last updated: April 1, 2026*
*For questions or suggestions, contact the Repo Guides maintainers through the usual project channels.*
