from typing import Any, Iterable
from openai import OpenAI
from langchain_openai import ChatOpenAI
from config.config import ModelConfig, EmbeddingConfig
from utils.openai_monitor import create_instrumented_http_client
from nemoguardrails import RailsConfig, LLMRails
from config.paths import CONFIG_GUARDRAILS_DIR
from config.settings import AppSettings

class LLMService:
    def __init__(self, settings: AppSettings) -> None:
        self._api_key = settings.openai.api_key

        self._http_client = create_instrumented_http_client()
        self._client = OpenAI(
            api_key=self._api_key,
            http_client=self._http_client,
        )

        self._guardrails = LLMRails(
            RailsConfig.from_path(str(CONFIG_GUARDRAILS_DIR))
        )

    @property
    def api_key(self) -> str:
        return self._api_key

    def chat(
        self,
        messages: list[dict[str, Any]],
        model: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        top_p: float | None = None,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | None = None,
    ) -> Any:
        kwargs: dict[str, Any] = {
            "model": model or ModelConfig.MODEL,
            "input": messages,
            "temperature": (
                temperature if temperature is not None else ModelConfig.TEMPERATURE
            ),
            "max_output_tokens": (
                max_output_tokens
                if max_output_tokens is not None
                else ModelConfig.MAX_TOKENS
            ),
            "top_p": top_p if top_p is not None else ModelConfig.TOP_P,
        }

        if tools is not None:
            kwargs["tools"] = tools
        if tool_choice is not None:
            kwargs["tool_choice"] = tool_choice

        return self._client.responses.create(**kwargs)

    def guardrails_generate(
        self,
        messages: list[dict[str, Any]],
        options: dict[str, Any],
    ) -> Any:
        return self._guardrails.generate(
            messages=messages,
            options=options,
        )

    def parse_structured(
        self,
        messages: list[dict[str, Any]],
        text_format: Any,
        model: str | None = None,
        temperature: float = 0.0,
        max_output_tokens: int | None = None,
    ) -> Any:
        return self._client.responses.parse(
            model=model or ModelConfig.MODEL,
            input=messages,
            temperature=temperature,
            max_output_tokens=(
                max_output_tokens
                if max_output_tokens is not None
                else ModelConfig.MAX_TOKENS
            ),
            text_format=text_format,
        )

    def embed_text(
        self,
        text: str,
        model: str | None = None,
    ) -> list[float]:
        response = self._client.embeddings.create(
            input=text,
            model=model or EmbeddingConfig.MODEL,
        )
        return response.data[0].embedding

    def embed_texts(
        self,
        texts: Iterable[str],
        model: str | None = None,
    ) -> list[list[float]]:
        text_list = list(texts)
        if not text_list:
            return []

        response = self._client.embeddings.create(
            input=text_list,
            model=model or EmbeddingConfig.MODEL,
        )
        return [item.embedding for item in response.data]

    def get_langchain_chat_model(
    self,
    model: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    top_p: float | None = None,
) -> ChatOpenAI:
        return ChatOpenAI(
            model=model or ModelConfig.MODEL,
            temperature=temperature if temperature is not None else ModelConfig.TEMPERATURE,
            max_tokens=max_tokens if max_tokens is not None else ModelConfig.MAX_TOKENS,
            model_kwargs={"top_p": top_p if top_p is not None else ModelConfig.TOP_P},
            api_key=self._api_key,
        )


_llm_service: LLMService | None = None


def setup_llm_service(settings: AppSettings) -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService(settings)
    return _llm_service


def get_llm_service() -> LLMService:
    if _llm_service is None:
        raise RuntimeError(
            "llm_service is not initialized. Call setup_llm_service() from the application entry point first."
        )
    return _llm_service


class _LLMServiceProxy:
    @staticmethod
    def chat(*args, **kwargs):
        return get_llm_service().chat(*args, **kwargs)

    @staticmethod
    def guardrails_generate(*args, **kwargs):
        return get_llm_service().guardrails_generate(*args, **kwargs)

    @staticmethod
    def parse_structured(*args, **kwargs):
        return get_llm_service().parse_structured(*args, **kwargs)

    @staticmethod
    def embed_text(*args, **kwargs):
        return get_llm_service().embed_text(*args, **kwargs)

    @staticmethod
    def embed_texts(*args, **kwargs):
        return get_llm_service().embed_texts(*args, **kwargs)

    @staticmethod
    def get_langchain_chat_model(*args, **kwargs):
        return get_llm_service().get_langchain_chat_model(*args, **kwargs)


llm_service = _LLMServiceProxy
