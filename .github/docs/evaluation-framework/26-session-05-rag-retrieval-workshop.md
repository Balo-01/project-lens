# Presentations: Session 5 RAG retrieval workshop

This bundle marks the shift from general chatbot QA to RAG-specific evaluation. It teaches reviewers to inspect the retrieved evidence before judging the generated answer, then supplements that workflow with a short glossary of core RAG metrics.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Session 5 - Testing Retrieval (RAG Part 1)](https://confluence.endava.com/spaces/RDL/pages/720306423/Session+5+-+Testing+Retrieval+RAG+Part+1) — basename `132-720306423-Session_5_-_Testing_Retrieval_RAG_Part_1` (page ID `720306423`)
- [Prompts and Matrixes](https://confluence.endava.com/spaces/RDL/pages/729809411/Prompts+and+Matrixes) — basename `133-729809411-Prompts_and_Matrixes` (page ID `729809411`)

## Learning goals / session intent

- Explain the RAG pipeline as retrieval first, generation second.
- Train reviewers to judge retrieval relevance, sufficiency, and chunk quality before they judge the answer.
- Build repeatable manual notes for missing, weak, or misleading context.
- Introduce the metric vocabulary that later RAG evaluations can use.

## Key lessons, exercises, and discussion threads

- Session `132` explains the basic RAG QA lens: relevance, sufficiency, chunking risk, and error tracing between retrieval failures and generation failures.
- The first workshop exercise in `132` uses factual, broad, and misleading queries to inspect retrieved documents and mark them as highly relevant, partially relevant, or irrelevant. The second asks testers to assign a sufficiency score from 1 to 5 and compare where human judgments differ.
- `132` also defines the intended artifacts: a Retrieval Evaluation Checklist, a Source Coverage Log, and Hallucination Risk Notes. Its suggested enhancements include meaning-preserving prompt variants, no-source challenges, and fact-tagging retrieved evidence.
- `133` is a compact metric glossary rather than a full workshop workbook. It names answer relevancy, faithfulness, context precision, contextual relevancy, contextual recall, and answer correctness, but the page is sparse and largely consists of brief definitions plus placeholder links.

## Expected takeaways for ProjectLens work

- ProjectLens RAG reviewers should treat missing or irrelevant retrieval context as its own defect class instead of folding every issue into answer quality.
- Manual relevance and sufficiency scoring is the core practical method in this bundle; the metrics page mainly provides terminology for later benchmark or automation work.
- This source set is stronger on workshop framing than on completed outputs, so it is best read as guidance for running retrieval QA rather than as a finished results report.
