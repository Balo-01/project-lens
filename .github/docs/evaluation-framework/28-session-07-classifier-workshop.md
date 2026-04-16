# Session 7: Classifier Basics, Edge Cases, and Data QA Workshop

This workshop summary captures the original Session 7 intent: introduce classifier evaluation through edge cases, manual error analysis, and small-scale training-data review so testers start thinking like data auditors as well as output testers.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Session 7 - Classifier Basics, Edge Cases & Data QA (Part 1)](https://confluence.endava.com/spaces/RDL/pages/720306427/Session+7+-+Classifier+Basics+Edge+Cases+Data+QA+Part+1) — basename `135-720306427-Session_7_-_Classifier_Basics_Edge_Cases_Data_QA_Part_1` (page ID `720306427`)

## Original vision / session intent

Session 7 introduced the foundations of classifier QA. The workshop was meant to teach participants how to probe decision boundaries with ambiguous inputs, track false positives and false negatives manually, and connect observed model failures back to issues in the underlying data.

## Key takeaways

- The session grounded participants in the main classifier patterns: **binary**, **multi-class**, and **multi-label** classification.
- Testers were asked to design **5-7 ambiguous or borderline inputs** to expose where labels become unclear and the model gets confused.
- A **manual confusion matrix** was part of the exercise so teams could log predictions against expectations and discuss whether false positives or false negatives were more dangerous.
- The workshop explicitly linked classifier failures to **duplicates**, **class imbalance**, **stereotypes**, and **ambiguous labels** in training or test data.
- Expected artifacts included a **Classifier Confusion Table**, **Edge Input Challenge Set**, and **Dataset Risk Log**.
- The session framed tester responsibility more broadly: not just judging outputs, but identifying whether flaws likely originate in the data itself.

## Implications for ProjectLens work

- ProjectLens classifier evaluation should include both **normal** and **borderline** cases to expose weak decision boundaries.
- QA should keep lightweight evidence of **prediction errors and their business risk**, especially where false positives and false negatives have different consequences.
- Data review needs to remain part of the evaluation loop, especially for **imbalance**, **duplicate samples**, and **biased wording**.
- Findings should help distinguish between problems caused by **model behavior** and problems rooted in the **dataset**.
