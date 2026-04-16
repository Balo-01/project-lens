# Data, Classifier, and Agent Implementation

This bundle is centered on travel-insurance workflow implementation rather than on generic chatbot features. The source pages cover synthetic-data generation, fraud-classifier training, and two travel-focused agents: one for policy creation and one for claims handling. Read together, they show a path from synthetic domain data, to a trained classifier, to stateful agent workflows that still leave some production integration as follow-up work.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Create dataset for fraud clasification model](https://confluence.endava.com/spaces/RDL/pages/809665305/Create+dataset+for+fraud+clasification+model) (`013-809665305`)
- [Create sintetic datasets for the AI Agent](https://confluence.endava.com/spaces/RDL/pages/765886526/Create+sintetic+datasets+for+the+AI+Agent) (`014-765886526`)
- [Train the classifier for fraud classification model](https://confluence.endava.com/spaces/RDL/pages/796492319/Train+the+classifier+for+fraud+classification+model) (`044-796492319`)
- [Travel Claims Agent](https://confluence.endava.com/spaces/RDL/pages/809240004/Travel+Claims+Agent) (`045-809240004`)
- [Travel Policy creation agent](https://confluence.endava.com/spaces/RDL/pages/803144606/Travel+Policy+creation+agent) (`046-803144606`)

## Original vision / intent
- Create synthetic and anonymized datasets for travel-insurance workflows and fraud analysis.
- Build a fraud-classification model for distinguishing legitimate from fraudulent claim interactions.
- Implement a travel policy workflow that can gather user inputs and generate a demo policy outcome.
- Implement a travel claims workflow that supports claim creation, status checks, validation, and escalation.
- Connect these capabilities to a broader agent-routing and human-escalation strategy.

## Key ideas or workstreams
- Generate synthetic fraud-dialogue data with varied tones, personas, and interaction patterns.
- Generate separate synthetic travel-policy and claims data grounded in travel-insurance business rules and edge cases.
- Train the fraud classifier with explicit preprocessing, split strategy, imbalance handling, and standard evaluation metrics.
- Build a travel policy agent around a structured intake, validation, pricing, confirmation, and document-generation flow.
- Build a travel claims agent around routed workflows such as FNOL-style claim intake and claim-status support.
- Use clarification, validation, escalation, and handoff patterns rather than assuming a single straight-line conversation.
- Treat persona adaptation and human-in-the-loop escalation as part of the agent behavior design.

## Important implementation or evaluation implications
- The data strategy is intentionally synthetic and anonymized, which is central to the source intent.
- The fraud dataset and the travel-workflow datasets serve different roles and should not be collapsed into one purpose.
- The classifier work reports more than raw accuracy and is framed around class imbalance and practical fraud-detection quality.
- The claims flow was not yet fully backed by the trained fraud classifier when the source pages were written.
- Model-storage and sharing constraints mattered operationally, so not all artifacts were expected to live comfortably inside the repository.

## Risks, caveats, or gaps
- Live classifier integration into the claims workflow remained incomplete in the source material.
- Some supporting operational concerns, including latency, guardrails, and richer handoff behavior, were left as next steps.
- External or manual handling of large model artifacts introduces deployment friction.
