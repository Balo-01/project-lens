# Evaluation strategy and plans

The source material combines a project-specific manual test plan, a project testing strategy, and a broader AI evaluation framework. Read together, they explain why ProjectLens evaluation starts as structured manual QA in Dev, with explicit roles, deliverables, entry and exit criteria, and only a conceptual view of later automation.

## Source pages
- [AI Evaluation Strategy & Plans](https://confluence.endava.com/spaces/RDL/pages/715620984/AI+Evaluation+Strategy+Plans) (`106-715620984`)
- [Project Evaluation plan](https://confluence.endava.com/spaces/RDL/pages/715620986/Project+Evaluation+plan) (`107-715620986`)
- [Project Evaluation strategy](https://confluence.endava.com/spaces/RDL/pages/715620988/Project+Evaluation+strategy) (`108-715620988`)

## Original vision / intent
- Provide a concrete master plan for manual chatbot and AI-system testing in the Dev environment.
- Define scope, tools, roles, reporting, risks, and entry or exit criteria for that manual work.
- Pair the project plan with a more general AI evaluation framework that describes lifecycle phases, module review, system review, HITL, and continuous improvement.
- Keep the first implementation phase grounded in exploratory and scenario-based manual QA rather than overstating automation.

## Key dimensions / artifacts / criteria
- **Project-specific manual plan:** in-scope conversation flows, intent handling, context retention, fallback behavior, OpenAI integration checks, exploratory testing in Dev, test data preparation, stakeholder walkthroughs, governance reports, defect logs, test execution reports, and final sign-off documents.
- **Roles, tools, and process:** Test Lead, Tester, Product Owner, Developer, and Business Analyst; Excel or Zephyr for case management, Jira for defects, Confluence for documentation, Teams for coordination, and Dev as the primary test environment.
- **Strategy layer:** manual exploratory, checklist-based, scenario-based, and session-based testing across chatbot, RAG, classifier, and AI-agent surfaces; out of scope for the first phase are automation, load or performance testing, and production-environment testing.
- **Generic framework layer:** lifecycle phases for planning, development or continuous evaluation, pre-deployment, deployment and monitoring, and continuous improvement; evaluation dimensions such as correctness, latency, robustness, safety, fairness, explainability, usability, and compliance; plus module-level review, system-level review, HITL, and governance.
- **Exit criteria preserved from the project plan:** all high and critical test cases passed, no open blocker or critical defects, QA and Product sign-off completed, and a final test summary report submitted.

## Implications for ProjectLens
- These pages are the clearest source for the repo’s original “manual first” evaluation posture.
- The strategy material supports broader system types than the initial chatbot-focused plan, but it still frames early execution as manual and Dev-based.
- The generic evaluation framework is useful vocabulary for long-term planning, yet it should only be mapped to repo capabilities where executable surfaces actually exist.

## Caveats / provenance notes
- Dates, milestones, and schedules in the project plan are planning artifacts rather than live repo commitments.
- The general-purpose framework section is conceptual guidance; it should not be restated as if ProjectLens already ships every listed automation or governance surface.
- This summary is source-derived from the live Confluence pages listed above. Use those live URLs, or the documented page IDs if needed, as the source of truth; the numbered basenames remain bundle identifiers only.
