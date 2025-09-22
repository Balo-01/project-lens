def build_prompt(context_chunks: list[str], user_input: str) -> str:
    context = "\n\n".join(context_chunks)
    prompt_template = f"""
You are a helpful assistant. Use the following context to answer the question.
Context:
{context}

Question:
{user_input}
"""
    return prompt_template.strip()
