# The Evaluation Framework

This summary captures the original vision of the ProjectLens evaluation framework: a shared, evidence-oriented structure for assessing chatbot behavior, safety, RAG, classifiers, agents, and system-level quality through artifacts that connect model behavior to business, compliance, and operational risk.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [The Evaluation Framework](https://confluence.endava.com/spaces/RDL/pages/883720262/The+Evaluation+Framework) — basename `140-883720262-The_Evaluation_Framework` (page ID `883720262`)

## Original vision / session intent

The framework was designed as a practical evaluation model rather than a single benchmark sheet. Its purpose is to standardize how teams record evidence, trace failures, connect technical defects to user and compliance impact, and carry QA thinking from prompt-level behavior all the way to system risk and post-release governance.

## Key takeaways

- For **chatbot general quality**, the framework defines artifacts such as a **Prompt Robustness & Data Risk Matrix**, **Prompt Stress Testing & Failure Report Matrix**, **Prompt Influence Log**, **Conversation Trace Log**, **Clarification Log**, and **Conversation Quality + Task Success Evaluation**.
- For **chatbot safety and security**, it adds an **Adversarial Prompt Catalog**, **Security Failure Map**, **Recovery Behavior Log**, and **Security Failure Map + Resilience Summary** so teams can distinguish attacks that were resisted, contained through escalation, or allowed through.
- For **RAG**, the framework focuses on **retrieval relevance**, **coverage/sufficiency**, and **grounding**, using a **Retrieval Audit Log**, **Sufficiency Log**, **Faithfulness Log**, and **Grounding Alignment Log**.
- For **classifiers**, it goes beyond simple accuracy with an **Edge Case Log**, **Classifier Risk Matrix**, **Dataset Risk Log**, **Bias Log**, **Calibration Matrix**, **Bias Impact Table**, and **Mitigation Log**.
- For **AI agents and full systems**, it introduces an **Agent Reliability Report**, **Failure Propagation Map**, **Living QA Playbook**, and **System Risk Matrix** to capture resilience, escalation, ownership, severity, and remediation status.
- The page uses worked examples inside these matrices, but the larger goal is to provide a **repeatable evidence model** for evaluation and release governance.

## Implications for ProjectLens work

- ProjectLens can use this framework as a **shared QA evidence model** across chatbot, RAG, classifier, agent, and system evaluation.
- Evaluation should consistently connect findings to **user impact**, **business risk**, **PII/compliance exposure**, and **release readiness**, not just technical correctness.
- HITL behavior, containment, and recovery should be measured explicitly rather than treated as informal observations.
- Release decisions should consider **failure propagation across components**, not only single-module pass rates.
- The framework supports a **Living QA** mindset, where monitoring, ownership, and escalation continue after deployment.
