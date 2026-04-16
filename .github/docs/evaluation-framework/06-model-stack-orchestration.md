# Model Stack and Orchestration

This bundle traces the intended progression from direct OpenAI calls, to a LangChain wrapper, to a LangGraph-based insurance agent with routing, retrieval, clarification, and guardrails. It also includes a model-selection spike that explains why different jobs should use different models or embeddings instead of a single default. Together, the sources describe a stack that grows from simple chat invocation into structured orchestration.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [General Insurance Agent via LangGraph](https://confluence.endava.com/spaces/RDL/pages/794067481/General+Insurance+Agent+via+LangGraph) (`024-794067481`)
- [Implement OpenAI calls with Python and OpenAI library](https://confluence.endava.com/spaces/RDL/pages/727613618/Implement+OpenAI+calls+with+Python+and+OpenAI+library) (`029-727613618`)
- [Integrate Langchain to wrap LLM calls](https://confluence.endava.com/spaces/RDL/pages/727613491/Integrate+Langchain+to+wrap+LLM+calls) (`030-727613491`)
- [OpenAI Model Trade-offs for Chat and Embeddings](https://confluence.endava.com/spaces/RDL/pages/726302747/OpenAI+Model+Trade-offs+for+Chat+and+Embeddings) (`034-726302747`)

## Original vision / intent
- Establish secure, configurable, and well-logged direct OpenAI chat calls.
- Wrap raw model invocation in a more maintainable abstraction without losing behavior parity.
- Add memory and prompt-management foundations for richer orchestration.
- Build a LangGraph-based insurance agent that can route work, retrieve evidence, ask clarifying questions, and apply guardrails.
- Choose chat models and embeddings deliberately based on cost, latency, context size, and reasoning needs.

## Key ideas or workstreams
- Implement a vanilla OpenAI helper with configurable parameters, safe error handling, and explicit logging.
- Introduce a LangChain wrapper that keeps the core chat behavior familiar while improving prompt and pipeline structure.
- Add instance-scoped conversation memory as a stepping stone toward more capable orchestration.
- Build a LangGraph flow that prepares inputs, runs guardrails, routes to the right path, retrieves context when needed, and generates the final answer.
- Normalize retrieved evidence so downstream answer rendering and references stay consistent.
- Support clarification and resume behavior for cases where critical information is missing.
- Treat model selection as task-specific, including separate considerations for chat models and embedding models.

## Important implementation or evaluation implications
- The architecture is cumulative: later orchestration work assumes the earlier configuration, logging, and prompt abstractions are in place.
- The LangChain layer is intended as a maintainable wrapper, not a wholesale behavior change from the direct OpenAI path.
- Structured routing and clarification are first-class parts of agent behavior, not incidental extras.
- Retrieval-backed answers are expected to preserve provenance, while fallback open-domain answers should avoid pretending to have policy-specific evidence.
- Model selection is treated as a tradeoff exercise by task rather than a one-size-fits-all default.

## Risks, caveats, or gaps
- The direct OpenAI source is internally inconsistent about how API keys are sourced, so that design point was not fully settled in the source material.
- LangChain memory is described as in-process and instance-scoped rather than fully persistent.
- Some specialized subgraphs were still positioned as follow-up work when the orchestration page was written.
- Model pricing and positioning guidance is time-sensitive by nature.
