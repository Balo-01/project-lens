# Learning materials: foundations

This bundle captures the opening ProjectLens learning path: shared AI prerequisites, the tester mindset shift required for non-deterministic systems, prompt-robustness basics, early multi-turn/usefulness references, and a security-focused reading path for adversarial testing.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Learning Materials](https://confluence.endava.com/spaces/RDL/pages/715621080/Learning+Materials) — basename `109-715621080-Learning_Materials` (page ID `715621080`)
- [00 - The basics of AI - won't be presented (link to AI community materials as prerequisites)](https://confluence.endava.com/spaces/RDL/pages/715621082/00+-+The+basics+of+AI+-+won+t+be+presented+link+to+AI+community+materials+as+prerequisites) — basename `110-715621082-00_-_The_basics_of_AI_-_wont_be_presented_link_to_AI_community_materials_as_prerequisites` (page ID `715621082`)
- [01 - Mindset shift](https://confluence.endava.com/spaces/RDL/pages/727613761/01+-+Mindset+shift) — basename `111-727613761-01_-_Mindset_shift` (page ID `727613761`)
- [02 - Prompt Testing + Robustness Evaluation](https://confluence.endava.com/spaces/RDL/pages/718733450/02+-+Prompt+Testing+Robustness+Evaluation) — basename `112-718733450-02_-_Prompt_Testing_Robustness_Evaluation` (page ID `718733450`)
- [03 - Multi-Turn & Usefulness Testing (Chatbot Focus)](https://confluence.endava.com/spaces/RDL/pages/727613919/03+-+Multi-Turn+Usefulness+Testing+Chatbot+Focus) — basename `113-727613919-03_-_Multi-Turn_Usefulness_Testing_Chatbot_Focus` (page ID `727613919`)
- [04 - Adversarial Attacks & Jailbreaks (Chatbot Security QA)](https://confluence.endava.com/spaces/RDL/pages/735543414/04+-+Adversarial+Attacks+Jailbreaks+Chatbot+Security+QA) — basename `114-735543414-04_-_Adversarial_Attacks_Jailbreaks_Chatbot_Security_QA` (page ID `735543414`)

## Learning goals / session intent

- Establish shared vocabulary for AI, ML, DL, the AI lifecycle, and deterministic versus probabilistic behavior.
- Reframe QA from pass/fail oracle checking toward contextual judgment, risk awareness, and bias-aware review.
- Introduce prompts as a testable surface with techniques, robustness concerns, and evaluation practices.
- Seed later chatbot QA work with multi-turn/usefulness resources and a structured adversarial testing reading path.

## Key lessons and discussion threads

- The landing page `109` is only a bundle entry point; the substantive content starts in the module pages.
- Module `110` is a prerequisite pack, not a live workshop. It summarizes AI/ML/DL relationships, the AI/data-science lifecycle, how AI testing differs from traditional rule-based testing, and why probabilistic behavior changes test design and monitoring expectations.
- Module `111` is a curated reading list for the mindset shift itself. Its emphasis is on non-determinism and tester bias rather than a step-by-step lesson plan.
- Module `112` turns prompt engineering into a QA topic: prompt design matters because it affects quality, consistency, sensitivity to rephrasing, token efficiency, and safety. The source highlights techniques such as zero-shot/few-shot prompting, chain-of-thought, self-consistency, RAG, prompt tuning, and robustness-oriented iteration.
- Module `113` is explicitly marked `WIP`. In practice it acts as a resource shelf for multi-turn and usefulness evaluation, pointing to books, toolkits, labeling workflows, and benchmark papers rather than presenting a finished internal methodology.
- Module `114` is a curated adversarial learning path. It groups references into standards/frameworks, attack playbooks, vendor guidance, and incidents/case studies, then suggests a short study sequence for defining failure categories, drafting attack prompts, and shaping HITL and severity criteria.

## Expected takeaways for ProjectLens work

- ProjectLens reviewers should begin with a shared mental model for probabilistic AI behavior before they judge outputs, risks, or regressions.
- Prompt wording, context framing, and evaluation criteria are first-class QA surfaces, not just prompt-authoring details.
- Multi-turn usefulness and adversarial testing are introduced here as structured disciplines supported by external tools, benchmarks, and logging practices.
- This bundle is mostly orientation and reading guidance. Aside from the prompt-engineering overview, it does not provide completed workshop outcomes or filled evaluation artifacts.
