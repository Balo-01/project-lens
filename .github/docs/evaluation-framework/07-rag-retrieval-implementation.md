# RAG Retrieval and Knowledge Ingestion

This bundle captures the intended retrieval backbone behind ProjectLens RAG mode. The source pages move from local pgvector setup and document preprocessing into repository methods, retrieval primitives, exact matching for named entities, a Basic-versus-RAG UI split, and a more advanced retriever with reranking and query rewriting. The overall vision is a retrieval stack that is operational, evidence-friendly, and resilient to common failure modes such as proper-noun misses.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Direct match override for key terms](https://confluence.endava.com/spaces/RDL/pages/760119414/Direct+match+override+for+key+terms) (`018-760119414`)
- [Exact match and cosine similarity search](https://confluence.endava.com/spaces/RDL/pages/760119444/Exact+match+and+cosine+similarity+search) (`021-760119444`)
- [Implement database and vector store functions](https://confluence.endava.com/spaces/RDL/pages/757399706/Implement+database+and+vector+store+functions) (`027-757399706`)
- [Knowledge ingestion at container startup](https://confluence.endava.com/spaces/RDL/pages/769786323/Knowledge+ingestion+at+container+startup) (`031-769786323`)
- [Mode selector: Basic chatbot vs RAG](https://confluence.endava.com/spaces/RDL/pages/771653655/Mode+selector+Basic+chatbot+vs+RAG) (`033-771653655`)
- [Optimize RAG with ranking and query rewriting](https://confluence.endava.com/spaces/RDL/pages/769786478/Optimize+RAG+with+ranking+and+query+rewriting) (`036-769786478`)
- [Preprocess documents and store in DB](https://confluence.endava.com/spaces/RDL/pages/758088826/Preprocess+documents+and+store+in+DB) (`040-758088826`)
- [Vector DB setup with Docker](https://confluence.endava.com/spaces/RDL/pages/757399579/Vector+DB+setup+with+Docker) (`047-757399579`)

## Original vision / intent
- Stand up a local vector-database stack that is easy for developers to run.
- Build repository-level functions for storing document chunks, embeddings, and similarity results.
- Ingest PDF and TXT knowledge into a searchable store with chunking and metadata.
- Combine semantic retrieval with exact matching for key entities and terms.
- Expose retrieval-augmented answering as an explicit app mode instead of hiding it behind the base chat flow.
- Keep the vector store synchronized with the current document set during container startup.

## Key ideas or workstreams
- Use Docker-backed PostgreSQL with pgvector as the retrieval foundation.
- Add preprocessing that cleans documents, splits them into chunks, generates embeddings, and stores metadata alongside content.
- Provide both cosine-similarity search and exact string matching so retrieval can handle both semantic similarity and precise entity lookup.
- Add named-entity-aware direct-match overrides to correct a known weakness of embedding-only retrieval.
- Introduce a conversation-locked mode selector so users can choose between Basic chat and RAG behavior.
- Evolve the retriever into a fused pipeline that merges signals, normalizes scores, reranks candidates, and can rewrite weak queries within bounded limits.
- Automate document ingestion, deletion cleanup, and startup synchronization so the knowledge store reflects the active document directory.

## Important implementation or evaluation implications
- Exact-match behavior is not cosmetic in these sources; it is meant to address real retrieval failures around proper nouns and key terms.
- RAG mode is deliberately heavier than Basic mode because it can involve NER, dual retrieval, reranking, and query rewriting.
- Retrieval outputs are expected to preserve source and chunk provenance for answer references and debugging.
- The ingestion flow is described as a synchronization process, not just a one-time load.
- The sources show iterative evolution in both schema design and retriever behavior, so the summary should reflect a progression rather than a single frozen design.

## Risks, caveats, or gaps
- The startup-ingestion flow called out a gap around detecting and reprocessing modified files.
- Reranking and query rewriting improve quality but add latency and token cost.
- The document-processing scope in these sources is limited to PDF and TXT inputs.
- The infrastructure notes include some setup sensitivity around the Docker and Python environment.
