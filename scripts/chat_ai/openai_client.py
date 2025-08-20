from openai import OpenAI

# Wraps OpenAI client creation so we can swap/change easily later
def create_client(api_key: str) -> OpenAI:
    return OpenAI(api_key=api_key)
