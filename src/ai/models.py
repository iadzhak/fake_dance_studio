from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from src.core.settings import settings


def get_model(temperature: int) -> BaseChatModel:
    # ChatOllama(model='qwen3.5:4b', validate_model_on_init=True)
    return ChatOpenAI(
        api_key=settings.yandex_api_key,
        base_url=settings.yandex_base_url,
        model=settings.yandex_model,
        organization=settings.yandex_organization,
        temperature=temperature
    )
