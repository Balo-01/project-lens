# Project scope and team

This summary captures the original ProjectLens vision: an insurance-first AI initiative that teaches both development and evaluation teams how to build, test, and mature AI systems from a basic chatbot into a multi-agent framework.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Project scope and description](https://confluence.endava.com/spaces/RDL/pages/713916771/Project+scope+and+description) — basename `138-713916771-Project_scope_and_description` (page ID `713916771`)
- [Project Team](https://confluence.endava.com/spaces/RDL/pages/713916735/Project+Team) — basename `139-713916735-Project_Team` (page ID `713916735`)

## Original vision / project intent

The project was conceived as both a delivery effort and a learning platform. It starts in the insurance domain, but the intended methodology is broader: build AI capabilities progressively, evaluate them systematically, and use the resulting framework as a reusable model for other industries.

## Key takeaways

- The planned maturity path moves through **3-4 milestones**: a basic chatbot, **RAG**, a **fine-tuned BERT-based classifier**, and finally a **multi-agent AI framework** for tasks such as policy purchase and claims support.
- The insurance scope centers on **broker** and **policyholder** personas, with general policy questions, quotation, and claims/FNOL flows across **Car**, **Household**, and **Trip** products. The source also envisions conversation styles such as **simple**, **fast**, and **detailed**.
- The target framework is intended to combine **retrieval**, **LLM evaluation**, and **system testing** so the solution can be refined toward production-grade quality.
- Planned technologies include **Python**, **OpenAI Python SDK**, **LangChain**, **LangGraph**, **DeepEval**, **RAGAS**, **Streamlit**, and **PyTorch and/or TensorFlow**.
- Operational requirements were part of the original scope from the start: **PII masking in logs**, configurable data retention, a **forget me** flow for test data, **human-in-the-loop escalation**, and observability for conversation IDs, tool traces, latency, token usage, and retrieval diagnostics.
- The draft non-functional goals call for **>=95% intent recognition**, **<2.5s latency**, **99% successful sandbox tool-call completion**, tentative **50 concurrent sessions**, and **one-week audit log retention**.
- Delivery and governance are organized across a **5-person core team**, an **AI development team**, and an **AI evaluation team**. The source names leadership across PM, SM/Tech Lead, BA, and two AI Tech Leads, then lists dedicated engineers and evaluators supporting build and QA work.

## Implications for ProjectLens work

- ProjectLens should preserve its **phased maturity model** instead of treating chatbot, RAG, classifier, and agent work as disconnected tracks.
- Evaluation needs to be built into the product architecture from the start, alongside retrieval, classification, and agent workflows.
- Privacy, auditability, observability, and **HITL** should remain first-class requirements rather than later additions.
- The insurance domain should guide the initial implementation, while the framework and evaluation approach stay portable to other domains.
