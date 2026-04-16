# RAG Artifact Gap

Use this file after a repo RAG run to avoid overstating what the JSON proves.

## What The Repo JSON Gives You

- per-case answers
- retrieved contexts
- summary averages
- faithfulness, context, and answer relevancy reasons and scores
- latency

## What Still Needs Manual Evidence

- Retrieval Audit Log
- Sufficiency Log
- Faithfulness Log
- Grounding Alignment Log

## Reporting Rule

- Treat `insurance_eval.json` as a measured input, not as the full evaluation pack.
- If the request is about release readiness or governance, add the manual evidence gaps explicitly.
- If the request is about the source travel golden set, state that the current repo run is only an approximation unless the travel cases were separately staged and executed.
