---
description: "Audit a ProjectLens repo-guides page for broken routing, stale links, missing companion updates, or mismatched references to agents, skills, prompts, instructions, docs, scripts, and workflows."
name: "Repo Guides Cross-Reference Audit"
argument-hint: "Provide the repo-guides file path or topic to audit."
agent: "agent"
tools: [read, search]
---
Audit the selected ProjectLens repo-guides surface for routing and reference quality.

- Check whether the page points to the correct local docs before raw Confluence source material.
- Verify that referenced scripts, workflows, agents, skills, prompts, and instructions exist and fit the described use case.
- Check for companion docs that should usually move together, such as README plus content index, or quality gates plus performance/governance summaries.
- Prefer concrete findings over broad commentary.
- If no issues stand out, say so explicitly and note any residual risk.

Output sections:

1. `Findings`
2. `Stale or missing references`
3. `Companion docs to review`
4. `Residual risks`
