---
description: "Draft ProjectLens repo-guides updates after repo, workflow, or evaluation-surface changes."
name: "Repo Guides Doc Sync"
argument-hint: "Describe the code, workflow, or documentation change that may require repo-guides updates."
agent: "agent"
tools: [read, search]
---
Review the described ProjectLens change and draft the repo-guides delta.

- Decide which docs should change among `.github/repo-guides/README.md`, `.github/repo-guides/CONTENT_INDEX.md`, the role guides, evaluation docs, development docs, and governance summaries.
- Use `.github/repo-guides/README.md` and `.github/repo-guides/CONTENT_INDEX.md` when the change affects navigation or where contributors should look first.
- Use `.github/copilot-instructions.md` and the relevant repo-guides agents, skills, prompts, or instructions when the AI-assisted maintenance map changes.
- Prefer concise, merge-ready bullets or paragraphs instead of vague reminders.
- Call out when no repo-guides update is needed.

Output sections:

1. `Docs to update`
2. `Suggested edits`
3. `Why each doc matters`
4. `Docs that can stay unchanged`
