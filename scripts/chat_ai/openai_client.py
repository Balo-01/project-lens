from openai import OpenAI

def create_client(api_key: str) -> OpenAI:
    return OpenAI(api_key=api_key)