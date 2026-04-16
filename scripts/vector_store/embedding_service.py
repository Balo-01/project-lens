from openai import OpenAI
from config.config import EmbeddingConfig


def get_embedding(text: str, api_key: str) -> list[float]:
    client = OpenAI(api_key=api_key)
    response = client.embeddings.create(
        input=text,
        model=EmbeddingConfig.MODEL
    )
    return response.data[0].embedding
