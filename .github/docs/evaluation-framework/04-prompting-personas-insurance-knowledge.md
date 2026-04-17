# Prompting, Personas, and Insurance Knowledge

These sources describe how ProjectLens intended to shape both the content and the tone of insurance answers. The bundle combines grounded insurance knowledge prompts, product and claims explanation behavior, greeting-time persona choice, in-chat persona switching, tone validation, and a summarization spike for longer conversations. The overall goal is a domain-grounded assistant that sounds different for different user types without losing consistency or factual discipline.

## Source pages

Source references below link each page title to the live Confluence URL. Use the documented page ID to look up the source directly if needed; the stable numbered basename is kept only as a bundle identifier.

- [Complex Insurance Explanations (Comparisons & Processes)](https://confluence.endava.com/spaces/RDL/pages/778698954/Complex+Insurance+Explanations+Comparisons+Processes) (`010-778698954`)
- [FAQ & Product Knowledge](https://confluence.endava.com/spaces/RDL/pages/752386906/FAQ+Product+Knowledge) (`023-752386906`)
- [Persona Selection Greeting](https://confluence.endava.com/spaces/RDL/pages/754647785/Persona+Selection+Greeting) (`037-754647785`)
- [Persona Switching via prompt Feature](https://confluence.endava.com/spaces/RDL/pages/745046029/Persona+Switching+via+prompt+Feature) (`038-745046029`)
- [Persona Tone Enforcement](https://confluence.endava.com/spaces/RDL/pages/754647214/Persona+Tone+Enforcement) (`039-754647214`)
- [Summarization Techniques](https://confluence.endava.com/spaces/RDL/pages/725451233/Summarization+Techniques) (`043-725451233`)

## Original vision / intent
- Answer common insurance questions from policy and FAQ material rather than from generic model behavior alone.
- Support more complex insurance explanations such as product comparisons and claims processes.
- Let users choose a persona at the start of the conversation and preserve that persona’s tone.
- Allow persona changes through natural-language requests during an active chat.
- Check whether generated replies actually match the intended persona tone.
- Explore summarization approaches that keep long conversations coherent without excessive context growth.

## Key ideas or workstreams
- Build a reusable prompt-construction path that assembles insurance knowledge from source documents before generating answers.
- Define task-specific answer behavior for FAQs, product comparisons, and claims guidance.
- Store the active persona in session state so greeting, prompt construction, and later turns stay aligned.
- Use prompt-based classification to detect whether the user is asking to switch persona.
- Add a tone-checking layer that validates output and records when answers drift from persona expectations.
- Compare extractive and abstractive summarization approaches, along with hybrid long-context strategies.
- Treat summarization as a support mechanism for continuity and efficiency rather than as a substitute for grounded knowledge.

## Important implementation or evaluation implications
- Persona settings only matter if they are propagated into the active system prompt and preserved across turns.
- The knowledge path is intended to stay grounded in curated insurance material and to avoid guessing when evidence is weak.
- Prompt rules are part of product behavior, including when to include or omit disclaimers and how to frame uncertainty.
- Tone enforcement is framed as validation and logging, not automatic rewriting of the visible answer.
- Summarization choices affect cost, continuity, and topic retention, so they need evaluation rather than blind adoption.

## Risks, caveats, or gaps
- Persona switching depends on prompt classification and can be confused with general style-change requests.
- Summary-of-summaries drift is a known risk for long conversations.
- The sources explicitly leave room for more end-to-end testing around persona fidelity, citations, and answer quality.
