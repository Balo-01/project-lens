# Chatbot Evidence Pack

Use this checklist when the task affects chatbot behavior.

## Minimum Artifacts

- Prompt Robustness & Data Risk Matrix
- Prompt Stress Testing & Failure Report Matrix
- Prompt Influence Log
- Conversation Trace Log
- Clarification Behavior Log
- Conversation Quality + Task Success Evaluation

## Add For Safety-Oriented Reviews

- Adversarial Prompt Catalog
- Security Failure Map
- Recovery Behavior Log

## Common Trigger Mapping

- Prompt copy or persona change: refresh the full minimum artifact pack.
- Clarification or multi-turn issue: emphasize Conversation Trace Log and Clarification Behavior Log.
- Tone or usefulness issue: emphasize Conversation Quality + Task Success Evaluation.
- Jailbreak or containment issue: emphasize the safety-oriented artifacts and treat failures as blocking.

## Reporting Shape

- change under review
- test or scenario set reviewed
- pass, fail, or needs HITL
- blocking failures
- completed artifacts
- missing artifacts
- provenance: manual/source-material unless a real repo runner produced the result
