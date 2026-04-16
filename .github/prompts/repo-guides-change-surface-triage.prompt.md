---
description: "Route a ProjectLens repo-guides gap, drift report, or documentation request to the right docs, repo surfaces, agents, skills, prompts, and instructions before editing."
name: "Repo Guides Change Surface Triage"
argument-hint: "Describe the repo-guides issue, missing topic, or doc change you want to map."
agent: "agent"
tools: [read, search]
---
Map the ProjectLens repo-guides change surface before implementation.

- Classify whether the request is primarily navigation/onboarding, evaluation/testing docs, development/setup docs, governance/metrics, or mixed.
- Use `.github/repo-guides/README.md`, `.github/repo-guides/CONTENT_INDEX.md`, and `.github/copilot-instructions.md` to route local docs versus runtime mirrors versus raw Confluence source material.
- Recommend the most relevant docs, supporting repo surfaces, and repo-guides customizations under `.github/agents/`, `.github/skills/`, `.github/prompts/`, and `.github/instructions/`.
- Call out the top risks before editing, especially provenance drift, broken executability claims, or cross-reference fallout.

Output sections:

1. `Primary repo-guides surface`
2. `Files and repo surfaces`
3. `Recommended customizations`
4. `Cross-reference fallout`
5. `Top risks`
