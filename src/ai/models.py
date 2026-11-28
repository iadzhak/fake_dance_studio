from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI


def get_model() -> BaseChatModel:
    # ChatOllama(model='qwen3.5:4b', validate_model_on_init=True)
    return ChatOpenAI(  # TODO: implement settings yandex llm
        api_key=lambda: '',
        base_url='',
        model='',
        organization='',
    )
