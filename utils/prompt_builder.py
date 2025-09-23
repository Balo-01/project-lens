def build_prompt(context_chunks: list[str], user_input: str, system_prompt: str) -> str:
    """
    Builds the final prompt for the LLM by combining the system prompt, retrieved context, and user question.

        Args:
            context_chunks (list[str]): Retrieved document chunks used as factual context.
            user_input (str): The original question asked by the user.
            system_prompt (str): Persona- and tone-aware prompt used to instruct the LLM's behavior.

        Returns:
            str: A complete prompt string ready to be sent to the LLM.
    """
    context = "\n\n".join(context_chunks)

    return f"""{system_prompt}

Context:
{context}

Question:
{user_input}
""".strip()
