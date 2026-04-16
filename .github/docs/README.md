# ProjectLens docs source navigation

This folder is the source-navigation companion to `.github/repo-guides/`.

Use the documentation surfaces in this order:

1. **Start in `.github/repo-guides/`** for repo-accurate setup, runtime behavior, evaluation workflow, and contributor guidance.
2. **Then use this README** as the second-layer map into the source-derived documentation surfaces.
3. **Then open [`evaluation-framework/000-UPLOAD-INDEX.md`](evaluation-framework/000-UPLOAD-INDEX.md)** for the normalized bundle index and collection map.
4. **Then use the relevant file in [`evaluation-framework/`](evaluation-framework/)** for source-derived orientation, workshop history, or topic-specific summaries.
5. **Open the matching live Confluence page from the bundle's `## Source pages` section or documented page ID only when you need exact source wording or full tables.**

The local repo guides remain the default entry point. The docs folder helps you navigate source material; it does not replace the repo-local guidance.

## What lives here

### `.github/docs/evaluation-framework/`

This normalized bundle is the source-derived navigation layer over the larger ProjectLens source set.

- Start with [`evaluation-framework/000-UPLOAD-INDEX.md`](evaluation-framework/000-UPLOAD-INDEX.md) for the human-readable collection map.
- Use [`evaluation-framework/bundle_manifest.json`](evaluation-framework/bundle_manifest.json) when tooling needs machine-readable family, title, and bundle metadata.
- Treat the numbered Markdown bundle files as **source-derived orientation aids**, not as repo-executable runtime guidance.
- Use the matching live Confluence page from a bundle's `## Source pages` section or documented page ID when a bundle summary is too compressed or you need exact source wording.
- If a numbered bundle file and the live Confluence page differ, prefer the live Confluence page.

### `.github/docs/staged-mirrors/` versus the repo-root `documents/`

- [`.github/docs/staged-mirrors/`](staged-mirrors/) holds staged assistant/source-navigation mirrors that support docs maintenance inside `.github/`.
- These `.github/docs/staged-mirrors/` files are **not** the application ingestion corpus.
- The repo-root `documents/` directory (`../../documents/` from here) remains the app-ingested corpus used by retrieval and ingestion workflows.

## Recommended paths

### If you need repo-accurate implementation or evaluation guidance

Start in:

- [`../repo-guides/README.md`](../repo-guides/README.md)
- [`../repo-guides/CONTENT_INDEX.md`](../repo-guides/CONTENT_INDEX.md)

### If you need learning or workshop context

Read in this order:

1. [`../repo-guides/learning-materials-and-workshops.md`](../repo-guides/learning-materials-and-workshops.md)
2. [`evaluation-framework/000-UPLOAD-INDEX.md`](evaluation-framework/000-UPLOAD-INDEX.md)
3. The relevant learning/workshop bundle in [`evaluation-framework/`](evaluation-framework/)
4. The matching live Confluence page from the bundle's `## Source pages` section or documented page ID if you need the canonical source record

These learning and workshop surfaces are for background, training context, and source traceability. They are not deployment, runtime, or test-execution instructions.

### If you need historical context behind a repo guide

- Start with the relevant repo guide.
- Use [`evaluation-framework/000-UPLOAD-INDEX.md`](evaluation-framework/000-UPLOAD-INDEX.md) to find the related source bundle family.
- Drop to the matching file in [`evaluation-framework/`](evaluation-framework/) and then to the matching live Confluence page by documented page ID only when the repo guide or bundle summary stops short.

## Maintenance note

When doc routing changes affect discoverability, keep these surfaces aligned together:

- `.github/repo-guides/README.md`
- `.github/repo-guides/CONTENT_INDEX.md`
- `.github/docs/README.md`
- `.github/copilot-instructions.md`
