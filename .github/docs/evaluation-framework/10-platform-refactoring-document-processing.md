# Platform Hardening: Containerization, Refactoring, and Document Processing

This bundle focuses on foundational platform work that makes the rest of the project easier to run and maintain. The source pages cover a local Docker runtime for the Streamlit app, a broad refactoring effort to improve structure and engineering hygiene, and a standalone utility for extracting plain text from PDFs. Together, they describe the enabling work behind portability, maintainability, and document preprocessing.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Containerize the Streamlit chatbot app](https://confluence.endava.com/spaces/RDL/pages/745439363/Containerize+the+Streamlit+chatbot+app) (`011-745439363`)
- [Core code refactoring](https://confluence.endava.com/spaces/RDL/pages/740917866/Core+code+refactoring) (`012-740917866`)
- [Extract and convert pdf content to plain text from path/link](https://confluence.endava.com/spaces/RDL/pages/741769606/Extract+and+convert+pdf+content+to+plain+text+from+path+link) (`022-741769606`)

## Original vision / intent
- Make the Streamlit chatbot runnable in a containerized local environment.
- Refactor the codebase to reduce redundancy, bugs, warnings, and maintainability issues.
- Standardize how configuration, constants, secrets, logging, and code organization are handled.
- Add a reusable utility for extracting and cleaning text from PDF inputs.

## Key ideas or workstreams
- Create and document a Docker-based local run flow for the Streamlit chatbot.
- Replace deprecated environment-handling choices with maintained alternatives.
- Improve code hygiene through warning cleanup, docstrings, removal of redundant files, and clearer directory structure.
- Centralize constants and keep secrets in environment files rather than in tracked code.
- Rework shared logging so reusable logger utilities are preferred over ad hoc logging in individual scripts.
- Keep model initialization organized at application startup instead of scattering it across the codebase.
- Provide a PDF-to-text script with options for output path, page limits, cleaning behavior, and header or footer trimming.
- Record dependency and license obligations for the extraction utility’s third-party libraries.

## Important implementation or evaluation implications
- The containerization scope is local-run focused and should not be interpreted as full deployment guidance.
- The refactoring page frames its changes as baseline engineering conventions that future work should follow.
- Configuration and secret handling are treated as architectural concerns, not just cleanup tasks.
- Shared utilities such as logging are meant to be reused instead of duplicated.
- The PDF extraction script is presented as a standalone preprocessing tool rather than as a complete ingestion pipeline.

## Risks, caveats, or gaps
- The refactoring story explicitly scoped itself to code merged up to a specific cutoff date, so later work was outside that cleanup pass.
- The environment-library change included an operational caveat about removing the deprecated package to avoid conflicts.
- The document-processing source is intentionally narrow and should not be read as broader workflow automation than it actually describes.
