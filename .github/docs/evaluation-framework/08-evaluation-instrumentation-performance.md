# Evaluation, Instrumentation, and Performance Analysis

These sources define how ProjectLens intended to measure quality, cost, and speed across chatbot and RAG work. The bundle combines runtime tracing, token and price estimation, metric selection from external evaluation frameworks, implemented chatbot metrics, latency studies for history strategies, and a more structured RAG evaluation path. Its unifying idea is that evaluation is both an offline quality discipline and a live observability practice.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Add profiling to identify slow-running parts of the system](https://confluence.endava.com/spaces/RDL/pages/806388231/Add+profiling+to+identify+slow-running+parts+of+the+system) (`006-806388231`)
- [Develop token usage and price estimator](https://confluence.endava.com/spaces/RDL/pages/740917850/Develop+token+usage+and+price+estimator) (`017-740917850`)
- [Evaluation metrics from DeepEval](https://confluence.endava.com/spaces/RDL/pages/735543347/Evaluation+metrics+from+DeepEval) (`020-735543347`)
- [Implement Chatbot Evaluation Metrics](https://confluence.endava.com/spaces/RDL/pages/739311846/Implement+Chatbot+Evaluation+Metrics) (`026-739311846`)
- [Latency of different chat history optimizations](https://confluence.endava.com/spaces/RDL/pages/737607964/Latency+of+different+chat+history+optimizations) (`032-737607964`)
- [RAG evaluation metrics](https://confluence.endava.com/spaces/RDL/pages/767001027/RAG+evaluation+metrics) (`041-767001027`)
- [RAGAS python library for evaluations](https://confluence.endava.com/spaces/RDL/pages/732922356/RAGAS+python+library+for+evaluations) (`042-732922356`)

## Original vision / intent
- Make slow parts of the system visible enough to diagnose bottlenecks.
- Track token usage and estimated cost per interaction or session.
- Select practical evaluation metrics for chatbot and RAG behavior using existing evaluation frameworks.
- Implement reusable evaluation logic for scoring chatbot responses.
- Compare chat-history optimization strategies in terms of latency and token tradeoffs.
- Build a repeatable RAG evaluation path with per-case outputs and aggregate reporting.

## Key ideas or workstreams
- Instrument the application with runtime traces that survive Streamlit reruns and can be reviewed after execution.
- Persist profiling output in a structured log and reconstruct call trees or bottleneck summaries from it.
- Add a modular token and cost estimator that can track usage at interaction and session level.
- Review DeepEval and RAGAS as candidate frameworks for quality assessment, especially for non-deterministic AI behavior.
- Implement chatbot metrics such as relevance, coherence or fluency, toxicity, and instruction adherence through a shared result model.
- Compare full-history, summarization, and state-compression strategies to understand the latency impact of long conversations.
- Build a RAG evaluation runner that records questions, contexts, answers, scores, reasoning, and latency.

## Important implementation or evaluation implications
- The profiling work chooses distributed-style tracing over traditional CPU profiling because the app is event-driven and I/O-heavy.
- Evaluation is broader than answer correctness alone; it also includes retrieval quality, safety, tool behavior, latency, and cost.
- RAG evaluation is expected to capture the retrieved evidence and the reasons behind scores, not just aggregate numbers.
- Token and cost tracking are presented as growing operational capabilities rather than as a fully closed monitoring surface.
- Chat-history compression is treated as a tradeoff: it can reduce context size, but summary or state updates introduce their own overhead and quality risks.

## Risks, caveats, or gaps
- LLM-as-judge evaluation is treated as useful but imperfect and should not be the only source of truth.
- The RAG evaluation material highlights dataset-quality concerns, including broader coverage and safer handling of real-world chat logs.
- Evaluation itself adds API cost and latency, so scale and cadence need to be managed deliberately.
- Some latency findings in the source material are exploratory rather than final operating guidance.
