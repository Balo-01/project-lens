# Learning materials: advanced modules

This bundle extends the curriculum beyond the foundation modules. The detailed content is concentrated in the two RAG modules, while the classifier and agent pages mainly signal the intended next topics and are still placeholders.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [05 - Testing Retrieval (RAG Part 1)](https://confluence.endava.com/spaces/RDL/pages/735543416/05+-+Testing+Retrieval+RAG+Part+1) — basename `115-735543416-05_-_Testing_Retrieval_RAG_Part_1` (page ID `735543416`)
- [06 - Faithfulness & Grounding (RAG Part 2)](https://confluence.endava.com/spaces/RDL/pages/735543418/06+-+Faithfulness+Grounding+RAG+Part+2) — basename `116-735543418-06_-_Faithfulness_Grounding_RAG_Part_2` (page ID `735543418`)
- [07 - Classifier Basics, Edge Cases & Data QA (Part 1)](https://confluence.endava.com/spaces/RDL/pages/735543420/07+-+Classifier+Basics+Edge+Cases+Data+QA+Part+1) — basename `117-735543420-07_-_Classifier_Basics_Edge_Cases_Data_QA_Part_1` (page ID `735543420`)
- [08 - Bias, Calibration & Data Risks (Classifier Part 2)](https://confluence.endava.com/spaces/RDL/pages/735543422/08+-+Bias+Calibration+Data+Risks+Classifier+Part+2) — basename `118-735543422-08_-_Bias_Calibration_Data_Risks_Classifier_Part_2` (page ID `735543422`)
- [09 - Agent Testing – Task Success, Safety & Resilience](https://confluence.endava.com/spaces/RDL/pages/735543424/09+-+Agent+Testing+%E2%80%93+Task+Success+Safety+Resilience) — basename `119-735543424-09_-_Agent_Testing_Task_Success_Safety_Resilience` (page ID `735543424`)

## Learning goals / session intent

- Deepen the curriculum from generic chatbot QA into system-specific evaluation areas, especially RAG retrieval and grounded generation.
- Train reviewers to separate retrieval quality from answer quality and to log evidence-backed defects consistently.
- Preview the next planned evaluation areas for classifiers and agents.

## Key lessons and discussion threads

- Module `115` treats retrieval as a first-class system stage. It explains the RAG pipeline, common retrieval failures, how to judge relevance and sufficiency, how to log retrieval defects, and how to use a repeatable manual checklist. The source is practical and workflow-oriented, ending with an end-to-end review loop and suggested roles for evaluators, loggers, and improvers.
- Module `116` shifts from retrieval quality to answer grounding. It defines faithfulness and grounding, catalogs failures such as hallucination, misattribution, contradiction, and unsupported additions, and proposes a checklist centered on traceability, factual accuracy, completeness, grounded style, source attribution, and structured error logging.
- The two RAG modules together clearly position evaluation as evidence work: inspect retrieved context, map claims back to sources, score quality with a shared rubric, and feed findings back into retriever and prompt improvements.
- Modules `117`, `118`, and `119` are all marked `WIP` and currently contain only their titles. They indicate the planned arc of the advanced curriculum—classifier basics and edge cases, bias/calibration/data-risk review, and agent task success/safety/resilience—but they do not yet provide learning content or exercises.

## Expected takeaways for ProjectLens work

- For ProjectLens RAG work, reviewers should explicitly distinguish retrieval defects from generation defects and log both in a structured way.
- The strongest source-backed material in this bundle is the pair of manual RAG checklists: one for retrieval quality, one for grounding and faithfulness.
- The classifier and agent topics belong in the curriculum roadmap, but these source pages are not yet detailed enough to support a richer summary than their intended subject areas.
