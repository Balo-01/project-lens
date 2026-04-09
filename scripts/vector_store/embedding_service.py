import os
from dotenv import load_dotenv
from openai import OpenAI
from config.config import EmbeddingConfig


def get_embedding(text: str) -> list[float]:
    load_dotenv()
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    response = client.embeddings.create(
        input=text,
        model=EmbeddingConfig.MODEL
    )
    return response.data[0].embedding
