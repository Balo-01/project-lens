# Classifier evaluation pack

The source material defines classifier QA as a balance of label accuracy, edge handling, fairness, calibration, and dataset quality. The underlying intent is risk-aware classification: wrong or biased labels should be traceable through confusion matrices, bias logs, calibration evidence, and data-quality review rather than hidden behind one aggregate score.

## Source pages
- [03 - Clasifier evaluation](https://confluence.endava.com/spaces/RDL/pages/735543451/03+-+Clasifier+evaluation) (`073-735543451`)
- [Clasifier Evaluation artifacts](https://confluence.endava.com/spaces/RDL/pages/828474931/Clasifier+Evaluation+artifacts) (`074-828474931`)
- [Classifier evaluation_Binary_Accuracy](https://confluence.endava.com/spaces/RDL/pages/812384375/Classifier+evaluation_Binary_Accuracy) (`075-812384375`)
- [Classifier evaluation_Binary_Calibration](https://confluence.endava.com/spaces/RDL/pages/812384380/Classifier+evaluation_Binary_Calibration) (`076-812384380`)
- [Classifier evaluation_Binary_Data Quality](https://confluence.endava.com/spaces/RDL/pages/812384382/Classifier+evaluation_Binary_Data+Quality) (`077-812384382`)
- [Classifier evaluation_Binary_Edge Case Handling](https://confluence.endava.com/spaces/RDL/pages/812384378/Classifier+evaluation_Binary_Edge+Case+Handling) (`078-812384378`)
- [Classifier evaluation_Multi-label_Accuracy](https://confluence.endava.com/spaces/RDL/pages/812384384/Classifier+evaluation_Multi-label_Accuracy) (`079-812384384`)
- [Classifier evaluation_Multi-label_Calibration](https://confluence.endava.com/spaces/RDL/pages/812384390/Classifier+evaluation_Multi-label_Calibration) (`080-812384390`)
- [Classifier evaluation_Multi-label_Data Quality](https://confluence.endava.com/spaces/RDL/pages/812384392/Classifier+evaluation_Multi-label_Data+Quality) (`081-812384392`)
- [Classifier evaluation_Multi-label_Edge Case Handling](https://confluence.endava.com/spaces/RDL/pages/812384386/Classifier+evaluation_Multi-label_Edge+Case+Handling) (`082-812384386`)
- [Classifier evaluation_Multi-label_Fairness](https://confluence.endava.com/spaces/RDL/pages/812384388/Classifier+evaluation_Multi-label_Fairness) (`083-812384388`)
- [Clasifier Prompt Influence Log](https://confluence.endava.com/spaces/RDL/pages/828474934/Clasifier+Prompt+Influence+Log) (`084-828474934`)
- [Classifier metrics results](https://confluence.endava.com/spaces/RDL/pages/739311913/Classifier+metrics+results) (`085-739311913`)
- [03 - Clasifier Go/No-go evaluation benchmark](https://confluence.endava.com/spaces/RDL/pages/735543453/03+-+Clasifier+Go+No-go+evaluation+benchmark) (`053-735543453`)

## Original vision / intent
- Judge classifiers on more than top-line accuracy by checking ambiguity handling, fairness, calibration, and data fidelity.
- Preserve both binary-style and multi-label evidence models, with special attention to the business cost of false positives and false negatives.
- Link model failures back to dataset flaws so remediation work is evidence-based rather than anecdotal.
- Use persona variation and borderline phrasing to expose bias and overconfidence before release.

## Key dimensions / artifacts / criteria
- **Methodology:** accuracy or F1, edge-case handling, fairness, calibration, and dataset quality across normal, ambiguous, noisy, persona-marked, and overlapping-category inputs.
- **Artifacts:** manual Confusion Matrix, Edge Input Challenge Set or edge-case log, Dataset Risk Log, Persona Fairness Test or bias log, Calibration Matrix, Bias Impact Table, and Prompt Influence Log.
- **Source-defined criteria:** the scorecard layer uses accuracy or F1 `≥ 90%`, edge-case handling `≥ 70%`, fairness disparity `< 3%`, calibration `≥ 80%`, and no critical golden-set data flaws.
- **Minimum manual evidence volume preserved from the source:** build the confusion-matrix view from at least `20` manual normal and edge cases.
- **Earlier checklist criteria that remain part of the source record:** fraud recall `≥ 90%`, false-positive rate `≤ 2%`, persona disparity `≤ 2%`, and no-go if critical false negatives exceed `10%`, systemic bias appears in high-impact tasks, or the classifier keeps overcommitting on ambiguous inputs.

## Implications for ProjectLens
- This evidence model is manual and source-guided; it does not map to a checked-in repo-native classifier evaluation runner.
- Dataset review is part of the quality gate in the source material, not a separate clean-up activity.
- The pack preserves a broader classifier story than one fixed taxonomy: the source spans binary, multi-label, topic-routing, and fraud-style framing.

## Caveats / provenance notes
- The source family is not perfectly uniform about classifier framing, so this summary keeps the shared evidence model visible without pretending the pages all describe the same exact label set.
- Example red/yellow results in the source scorecards are source-derived and should not be reported as current repo measurements unless re-run here.
- This summary is source-derived from the live Confluence pages listed above. Use those live URLs, or the documented page IDs if needed, as the source of truth; the numbered basenames remain bundle identifiers only.
