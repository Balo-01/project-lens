# AI Development Workflow and Delivery Criteria

This summary combines the high-level development-plan landing page with the developer-facing Definition of Ready and Definition of Done. Together, the sources position the development plan as the team’s navigation hub and define the minimum conditions for starting work, reviewing it, and closing it with consistent quality. The emphasis is on reducing ambiguity before development starts and reducing hidden follow-up work before a task is marked complete.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [AI development plan](https://confluence.endava.com/spaces/RDL/pages/720307367/AI+development+plan) (`002-720307367`)
- [Definition of Ready & Definition of Done](https://confluence.endava.com/spaces/RDL/pages/721815184/Definition+of+Ready+Definition+of+Done) (`016-721815184`)

## Original vision / intent
- Give the team a single reference point for project objectives, design material, implementation work, and supporting guides.
- Keep onboarding, sprint planning, feature work, and review anchored in the same development-plan space.
- Prevent poorly prepared tasks from entering active development.
- Standardize what “done” means from a developer perspective.
- Align product owner, developers, and reviewers around shared expectations.

## Key ideas or workstreams
- Use the development-plan page as a directory for major project components and implementation topics.
- Treat a task as ready only when the business goal, scope, acceptance criteria, dependencies, estimate, and priority are clear.
- Keep unprepared tasks in backlog rather than pulling them into a sprint.
- Treat a task as done only when acceptance criteria are met, code is committed, reviewed, manually tested, documented, and left in a deployable or demonstrable state.
- Expect at least two peer approvals through a pull request before work is considered complete.
- Use the published checklists during planning, implementation, and review.
- Evolve the definitions over time through team feedback and retrospectives.

## Important implementation or evaluation implications
- Acceptance criteria need to be explicit and testable before development starts.
- Manual testing and peer review are part of the delivery contract, not optional extras.
- Documentation updates are included in the definition of done.
- Responsibility is shared: product helps establish readiness, while developers and reviewers help establish done.
- The development-plan page is a navigation surface, so the detailed implementation expectations live in the linked component documents rather than on the hub itself.

## Risks, caveats, or gaps
- The development-plan source is intentionally broad and does not spell out a detailed execution model by itself.
- The workflow guidance is developer-oriented and does not attempt to define wider release governance.
- The sources mention correct branch usage and review discipline, but they do not define a formal branching strategy.
