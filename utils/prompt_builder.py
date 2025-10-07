def build_prompt(
    context_chunks: list[str],
    user_input: str,
    system_prompt: str,
    extra_context: str = ""
) -> str:
    """
    Builds the final prompt for the LLM by combining the system prompt, retrieved context, and user question.
    Optionally adds policy records or other fixed knowledge into extra_context.
    """
    context = "\n\n".join(context_chunks)
    if extra_context:
        context += "\n\n" + extra_context

    return f"""{system_prompt}

Context:
{context}

Question:
{user_input}
""".strip()
