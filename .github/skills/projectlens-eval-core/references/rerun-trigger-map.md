# ProjectLens Rerun Trigger Map

Map the change type to the minimum rerun scope and evidence refresh.

## Prompt, Persona, System-Prompt, Or Policy-Copy Changes

- Rerun: chatbot golden set
- Also rerun RAG if answer framing or grounding changed
- Refresh:
  - Prompt Robustness & Data Risk Matrix
  - Prompt Influence Log
  - Conversation Quality + Task Success Evaluation
  - relevant RAG grounding logs when needed

## Corpus, Chunking, Embedding, Retrieval, Or Reranking Changes

- Rerun: RAG golden set
- Also rerun the whole-project benchmark when downstream workflows depend on those documents
- Refresh:
  - Retrieval Audit Log
  - Sufficiency Log
  - Faithfulness Log
  - Grounding Alignment Log

## Labels, Routing Rules, Thresholds, Or Training-Data Changes

- Rerun: classifier golden set
- Also review end-to-end handoffs when routing affects later modules
- Refresh:
  - Edge Case Log
  - Classifier Risk Matrix
  - Bias Log
  - Calibration Matrix
  - Mitigation Log

## Tool, API, Agent-Graph, Or Approval-Logic Changes

- Rerun: agent golden set
- Also review representative end-to-end scenarios
- Refresh:
  - Agent Reliability Report
  - conversation trace
  - action log
  - Failure Propagation Map
  - System Risk Matrix

## Governance, HITL, Or Monitoring-Policy Changes

- Rerun: whole-project benchmark and living-QA review
- Refresh:
  - Living QA Playbook
  - Executive Go/No-Go Scorecard
  - System Risk Matrix
