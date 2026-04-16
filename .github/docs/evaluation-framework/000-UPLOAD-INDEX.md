# ProjectLens evaluation-framework bundle index

`000-UPLOAD-INDEX.md` keeps its legacy filename for compatibility, but it now serves as the human-readable index for the normalized bundle rooted at `.github/docs/evaluation-framework/`.

> **Live source note:** All `33` numbered summary bundle files include explicit live Confluence links in their `## Source pages` sections. Use those URLs as the source record, and if a link format changes, look up the page directly by the documented page ID in the same section.

## Purpose of `.github/docs/evaluation-framework/`

This directory is the canonical summary-navigation bundle for the ProjectLens evaluation-framework source set. Each numbered file in the collection is a curated summary of related source material so reviewers can orient themselves quickly before going back to the live Confluence links in each bundle file's `## Source pages` section.

It remains a `.github` navigation surface rather than the app-ingested `documents/` corpus.

These files are not raw Confluence export bundles, upload-pack artifacts, or stitched source dumps. They are repaired summary documents designed to describe the source set, highlight the main themes, and point readers back to the original materials when they need full detail.

## Supporting source surface

- Canonical bundle root: `.github/docs/evaluation-framework/`
- Live source record: the live Confluence URLs documented in each bundle file's `## Source pages` section
- Fallback source lookup: the Confluence page ID documented beside each source-page link
- Machine-readable bundle metadata: `.github/docs/evaluation-framework/bundle_manifest.json`

If any summary phrasing differs from the original source content, use the live Confluence URL in the relevant `## Source pages` section as the source of truth. If needed, look up the page directly by the documented page ID. The stable numbered basenames remain navigation identifiers for this normalized bundle; they do not imply checked-in raw exports or PDF captures.

## Collection counts

- Top-level files in `.github/docs/evaluation-framework/`: `35`
- Markdown files at the bundle root: `34`
- Summary bundle files (`01-33*.md`): `33`
- Metadata files (`000-UPLOAD-INDEX.md` and `bundle_manifest.json`): `2`
- Summary markdown breakdown: `33` bundle summaries plus `1` directory index
- JSON files at the bundle root: `1`

## Bundle families

- **01-10 — Development and implementation** (`10` files): Product, prompting, guardrails, orchestration, retrieval, agent/data, and platform-hardening summaries.
- **11-19 — Evaluation and release readiness** (`9` files): Governance, module QA packs, golden sets, automation, strategy, and go/no-go summaries.
- **20-31 — Learning materials and workshop content** (`12` files): Learning-path summaries plus presentation and workshop materials for chatbot, RAG, classifier, agent, and end-to-end QA practice.
- **32-33 — Project framing and standalone references** (`2` files): Program framing, team/scope context, and the standalone evaluation framework summary.

## File-by-file index

### 01-10 — Development and implementation

Product, prompting, guardrails, orchestration, retrieval, agent/data, and platform-hardening summaries.

| File | Title | Concise description |
| --- | --- | --- |
| `01-root-landing.md` | ProjectLens AI Development and Evaluation Overview | Top-level landing page for the ProjectLens AI development and evaluation source material. |
| `02-dev-overview-workflow.md` | AI Development Workflow and Delivery Criteria | High-level development plan plus workflow and delivery expectations. |
| `03-chat-experience-memory-session-state.md` | Chat Experience, Session Memory, and Conversation State | Implementation work around the Streamlit chat UX, history, state, and token/cost visibility. |
| `04-prompting-personas-insurance-knowledge.md` | Prompting, Personas, and Insurance Knowledge | Persona behavior, product knowledge, insurance guidance, and prompt-facing content decisions. |
| `05-guardrails-domain-control.md` | Guardrails and Insurance Domain Control | Domain restriction, guardrails implementation, and safety-oriented filtering work. |
| `06-model-stack-orchestration.md` | Model Stack and Orchestration | Core model integration choices including OpenAI calls, LangChain, and LangGraph agents. |
| `07-rag-retrieval-implementation.md` | RAG Retrieval and Knowledge Ingestion | Vector DB setup, ingestion, retrieval, ranking, and RAG mode implementation. |
| `08-evaluation-instrumentation-performance.md` | Evaluation, Instrumentation, and Performance Analysis | Evaluation metrics, performance profiling, and latency or token-estimation work. |
| `09-data-classifier-agent-implementation.md` | Data, Classifier, and Agent Implementation | Classifier datasets, training, and travel-policy or travel-claims agent work. |
| `10-platform-refactoring-document-processing.md` | Platform Hardening: Containerization, Refactoring, and Document Processing | Containerization, refactoring, and document extraction or preprocessing work. |

### 11-19 — Evaluation and release readiness

Governance, module QA packs, golden sets, automation, strategy, and go/no-go summaries.

| File | Title | Concise description |
| --- | --- | --- |
| `11-evaluation-governance-and-benchmarks.md` | Evaluation governance and module benchmarks | The main evaluation plan, release gates, module checklists, and go/no-go benchmark definitions. |
| `12-chatbot-evaluation-pack.md` | Chatbot evaluation pack | Chatbot evaluation methodology, artifacts, metrics, and prompt influence notes. |
| `13-rag-evaluation-pack.md` | RAG evaluation pack | RAG evaluation methodology, artifacts, metrics, and prompt influence notes. |
| `14-classifier-evaluation-pack.md` | Classifier evaluation pack | Classifier evaluation methodology, artifacts, metrics, and prompt influence notes. |
| `15-ai-agents-evaluation-pack.md` | AI agents evaluation pack | AI-agent evaluation methodology, artifacts, metrics, and prompt influence notes. |
| `16-full-project-go-no-go.md` | Full-project go / no-go | System-level benchmark, whole-project metrics, and go/no-go framing. |
| `17-golden-sets.md` | Golden sets | Golden-set overview plus module-specific golden-set pages. |
| `18-automation-metrics-and-methodology.md` | Automation metrics and methodology | Automation-oriented evaluation metrics and the testing-methodology page grouped together. |
| `19-evaluation-strategy-and-plans.md` | Evaluation strategy and plans | Standalone evaluation strategy and planning pages outside the main evaluation-plan subtree. |

### 20-31 — Learning materials and workshop content

Learning-path summaries plus presentation and workshop materials for chatbot, RAG, classifier, agent, and end-to-end QA practice.

| File | Title | Concise description |
| --- | --- | --- |
| `20-learning-materials-foundations.md` | Learning materials: foundations | Learning-material overview and the foundation modules for testing mindset, robustness, and chatbot QA. |
| `21-learning-materials-advanced.md` | Learning materials: advanced modules | Advanced learning modules for RAG, classifiers, and agent testing. |
| `22-presentations-overview-session-00-01.md` | Presentations: overview, Session 00, and Session 1 | Presentation structure plus the initial presentation materials and first session. |
| `23-session-02-robustness-workshop.md` | Presentations: Session 2 robustness workshop | Session 2 materials plus related prompts, outcome, and matrices. |
| `24-session-03-chatbot-qa-workshop.md` | Presentations: Session 3 chatbot QA workshop | Session 3 materials and its outcome page. |
| `25-session-04-adversarial-workshop.md` | Presentations: Session 4 adversarial workshop | Session 4 presentation material focused on adversarial and jailbreak testing. |
| `26-session-05-rag-retrieval-workshop.md` | Presentations: Session 5 RAG retrieval workshop | Session 5 presentation material and related prompts/matrices. |
| `27-session-06-faithfulness-grounding-workshop.md` | Session 6: Faithfulness and Grounding Workshop | Session 6 presentation material focused on RAG grounding and faithfulness. |
| `28-session-07-classifier-workshop.md` | Session 7: Classifier Basics, Edge Cases, and Data QA Workshop | Session 7 classifier basics, edge cases, and data-QA presentation material. |
| `29-session-08-bias-calibration-workshop.md` | Session 8: Bias, Calibration, and Data Risks Workshop | Session 8 classifier bias, calibration, and data-risk presentation material. |
| `30-session-09-agent-testing-workshop.md` | Session 9: Agent Testing Workshop | Session 9 presentation material focused on agent task success, safety, and resilience. |
| `31-session-10-system-qa-workshop.md` | Session 10: End-to-End System QA and Living QA Strategy | Session 10 presentation material focused on end-to-end system QA and living QA strategy. |

### 32-33 — Project framing and standalone references

Program framing, team/scope context, and the standalone evaluation framework summary.

| File | Title | Concise description |
| --- | --- | --- |
| `32-project-scope-and-team.md` | Project scope and team | Project overview material covering scope and team composition. |
| `33-evaluation-framework-standalone.md` | The Evaluation Framework | Standalone evaluation-framework page kept as its own summary artifact. |

## Notes

- `bundle_manifest.json` is the machine-readable companion to this index and uses the same bundle list, titles, families, and counts.
- Every numbered bundle now uses its `## Source pages` section to link directly to the live Confluence pages it summarizes; if needed, use the documented page ID in that section to look up the source page directly.
- The numbered summary files are the maintained entry points for quick review; the normalized bundle root `.github/docs/evaluation-framework/` is the canonical location for this collection.
