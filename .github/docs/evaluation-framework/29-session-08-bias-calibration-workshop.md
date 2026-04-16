# Session 8: Bias, Calibration, and Data Risks Workshop

This workshop summary captures the original Session 8 intent: extend classifier QA beyond accuracy and into fairness, uncertainty, and data-risk review through practical manual testing.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Session 8 - Bias, Calibration & Data Risks (Classifier Part 2)](https://confluence.endava.com/spaces/RDL/pages/720306429/Session+8+-+Bias+Calibration+Data+Risks+Classifier+Part+2) — basename `136-720306429-Session_8_-_Bias_Calibration_Data_Risks_Classifier_Part_2` (page ID `720306429`)

## Original vision / session intent

Session 8 expanded the classifier workshops from edge-case handling into fairness and calibration. The goal was to help testers check whether the same intent is treated consistently across personas, whether the model shows appropriate uncertainty on borderline inputs, and whether training data reinforces harmful patterns.

## Key takeaways

- The session focused on bias types such as **demographic**, **sentiment**, and **geographic** bias, with manual testing rather than automated fairness metrics.
- **Calibration** was treated as a practical QA concern: a better model should reveal uncertainty on unclear cases instead of confidently guessing.
- Testers compared predictions across persona variants such as **single mother**, **elderly customer**, and **student** to look for unfair shifts in response or label.
- Data review looked for **skewed class distributions**, **stereotyped wording**, and **labels that reinforce harmful patterns**.
- Expected workshop artifacts were a **Bias Log**, **Calibration Matrix**, and **Bias Impact Table**.
- The session tied bias and overconfidence directly to potential stakeholder harm in domains like insurance, banking, and healthcare.

## Implications for ProjectLens work

- ProjectLens should include **persona-variation tests** when evaluating classifier behavior for fairness risk.
- Evaluation should treat **confident-but-wrong predictions** as a higher-risk failure mode than safe uncertainty or refusal.
- Dataset audits should remain part of release readiness so bias is traced back to **data quality**, not only surface behavior.
- Bias findings should be reported in terms of **real-world impact**, not only abstract model metrics.
