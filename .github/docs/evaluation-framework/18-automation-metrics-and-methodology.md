# Automation metrics and methodology

The source material is a metric and method inventory, not a release scorecard. Its purpose is to give ProjectLens a shared vocabulary for how AI quality could be measured across LLMs, chatbots, RAG systems, safety review, and agent behavior without implying that every listed method is already automated in the repository.

## Source pages
- [Automation evaluation metrics](https://confluence.endava.com/spaces/RDL/pages/727613766/Automation+evaluation+metrics) (`104-727613766`)
- [Testing methodologies](https://confluence.endava.com/spaces/RDL/pages/713916777/Testing+methodologies) (`105-713916777`)

## Original vision / intent
- Assemble a reusable menu of evaluators and testing techniques across different AI system types.
- Separate general LLM measurement ideas from chatbot-specific, RAG-specific, safety, and agent-oriented checks.
- Connect measurement ideas to practical QA outputs such as reports, scripts, regression plans, and audit templates.
- Support future automation planning while keeping the source material explicit that this is methodology guidance, not proof of implementation.

## Key dimensions / artifacts / criteria
- **Metric inventory:** textual similarity measures such as Similarity, F1, BLEU, GLEU, ROUGE, and METEOR; RAG-oriented measures such as retrieval quality, document retrieval, groundedness, Groundedness Pro, relevance, and response completeness; safety or security evaluators such as hate and unfairness, violence, self-harm, content safety, protected materials, code vulnerability, and ungrounded attributes; and agent-oriented measures such as intent resolution, task adherence, and tool-call accuracy.
- **Testing methodology inventory:** prompt testing, content evaluation, hallucination testing, bias and toxicity checks, functional and non-functional testing, regression testing, conversational flow testing, memory and context testing, retrieval and grounding validation, RAG security probes, and shared input, output, model, data, and privacy layers.
- **QA outputs named by the source:** AI or LLM test plans, regression strategy and model-versioning docs, prompt test cases, scenario-based chat flows, explainability and ethics checklists, metrics reports, Python scripts, CLI commands, integrated pipelines, and audit templates.
- **Criteria:** the source pages do not define hard go / no-go thresholds; their main contribution is the evaluator inventory, test-method menu, and output taxonomy.

## Implications for ProjectLens
- The safest use of these pages is as a planning and terminology aid, then to mark any real repo execution separately as repo-measured.
- Named tools, frameworks, and benchmark families in the source are examples or recommendations, not proof that ProjectLens already wires them into automation.
- The pages are useful for comparing future automation proposals against the original methodology vocabulary.

## Caveats / provenance notes
- Because the source mixes metrics, methods, and deliverables on the same pages, a faithful summary must keep “how to measure” separate from “what exists today.”
- Tool names and framework references are generic AI guidance unless the repo contains a corresponding executable surface.
- This summary is source-derived from the live Confluence pages listed above. Use those live URLs, or the documented page IDs if needed, as the source of truth; it intentionally avoids overstating automation.
