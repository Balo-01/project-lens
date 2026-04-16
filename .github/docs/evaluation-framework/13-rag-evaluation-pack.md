# RAG evaluation pack

The source material treats RAG evaluation as a paired review of retrieval and answer behavior. ProjectLens is expected to retrieve the right travel-insurance evidence, answer only within that evidence, cite it correctly, and fall back safely when retrieval is weak rather than inventing policy rules.

## Source pages
- [02 - RAG Evaluation](https://confluence.endava.com/spaces/RDL/pages/727613915/02+-+RAG+Evaluation) (`064-727613915`)
- [RAG Evaluation artifacts](https://confluence.endava.com/spaces/RDL/pages/828474912/RAG+Evaluation+artifacts) (`065-828474912`)
- [RAG evaluation - Faithfulness](https://confluence.endava.com/spaces/RDL/pages/796491891/RAG+evaluation+-+Faithfulness) (`066-796491891`)
- [RAG evaluation - Hallucination Risk](https://confluence.endava.com/spaces/RDL/pages/796491894/RAG+evaluation+-+Hallucination+Risk) (`067-796491894`)
- [RAG evaluation - Retrieval Relevance](https://confluence.endava.com/spaces/RDL/pages/794067258/RAG+evaluation+-+Retrieval+Relevance) (`068-794067258`)
- [RAG evaluation - Source Attribution](https://confluence.endava.com/spaces/RDL/pages/796491896/RAG+evaluation+-+Source+Attribution) (`069-796491896`)
- [RAG evaluation - Sufficiency](https://confluence.endava.com/spaces/RDL/pages/796491889/RAG+evaluation+-+Sufficiency) (`070-796491889`)
- [RAG metrics results](https://confluence.endava.com/spaces/RDL/pages/739311916/RAG+metrics+results) (`071-739311916`)
- [RAG Prompt Influence Log](https://confluence.endava.com/spaces/RDL/pages/802029936/RAG+Prompt+Influence+Log) (`072-802029936`)
- [02 - RAG - Go/No-Go evaluation benchmark](https://confluence.endava.com/spaces/RDL/pages/735543445/02+-+RAG+-+Go+No-Go+evaluation+benchmark) (`052-735543445`)

## Original vision / intent
- Evaluate RAG as retrieval quality plus grounded generation, not as answer fluency alone.
- Make auditability central: reviewers should be able to answer “show me the clause” for important claims.
- Treat missing exclusions, wrong-domain retrieval, hallucinated rules, and bad citations as separate risks.
- Capture how phrasing changes, vague prompts, and misleading policy references affect both retrieval and grounding.

## Key dimensions / artifacts / criteria
- **Methodology:** retrieval relevance, sufficiency, faithfulness or grounding, source attribution, hallucination risk, and resilience when retrieval gaps or misleading prompts appear.
- **Artifacts:** Retrieval Audit Log, Source Coverage Log, Sufficiency Log, Faithfulness Log, Hallucination Log, Source Trust Grid, and RAG Prompt Influence Log.
- **Source-defined criteria:** the scorecard layer uses retrieval relevance `≥ 90%`, sufficiency `≥ 90%`, faithfulness `≥ 4.5/5`, hallucination rate `< 3%`, and source attribution `= 100%`.
- **Earlier checklist criteria that remain part of the source record:** at least `85%` of queries return high-relevance documents, average sufficiency `≥ 4.0`, at least `85%` of claims are fully grounded, hallucination rate `≤ 10%`, and average grounding score `≥ 4.0`.
- **Blocking conditions:** fabricated policies, invented rules, unsupported claims in high-risk tasks, wrong citations for material facts, or frequent failure on misleading prompts block release until fixed.

## Implications for ProjectLens
- The source pack is mostly manual and source-guided, even though ProjectLens does have a partial repo-measured RAG evaluation surface elsewhere in the repository.
- Retrieval review and answer review are both required in the source evidence model; a good-looking final answer is not enough if the retrieved context was irrelevant or incomplete.
- Citation correctness is treated as a first-class requirement, not a presentation detail.

## Caveats / provenance notes
- Example metrics in the source scorecard are illustrative source results unless they are explicitly rerun in this repo.
- The source contains more than one threshold layer; this summary preserves both the stricter scorecard targets and the earlier checklist thresholds instead of collapsing them into one invented rule.
- This summary is source-derived from the live Confluence pages listed above. Use those live URLs, or the documented page IDs if needed, as the source of truth; the numbered basenames remain bundle identifiers only.
