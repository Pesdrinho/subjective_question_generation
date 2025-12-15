"""
Módulo de configuração e utilitários para LLMs.

Este módulo centraliza as configurações e funções utilitárias
para interação com diferentes modelos de linguagem.
"""

from crewai import LLM
import os
from dotenv import load_dotenv
from litellm import completion
from typing import Any

from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI

# Carregar variáveis de ambiente
load_dotenv()

# ===================================================================================================== #
#                                    LLMs a serem usados pelos agentes                                  #
# ===================================================================================================== #

deepseek_chat = LLM(
    model="openrouter/deepseek/deepseek-chat-v3-0324:free",
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

gemini_pro = LLM(
    model="openrouter/google/gemini-2.5-pro-exp-03-25:free",
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

gemini_flash = ChatOpenAI(
    openai_api_key=os.getenv("OPENROUTER_API_KEY"),
    openai_api_base="https://openrouter.ai/api/v1",
    model="google/gemini-2.5-flash",
    temperature=0,
    verbose=True
)

grok_4_1 = ChatOpenAI(
    openai_api_key=os.getenv("OPENROUTER_API_KEY"),
    openai_api_base="https://openrouter.ai/api/v1",
    model="x-ai/grok-4.1-fast",
    temperature=0,
    verbose=True
)

gemini_flash_thinking = LLM(
    model="openrouter/google/gemini-2.5-flash:thinking",
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

gpt4_1_nano = LLM(
    model="openrouter/openai/gpt-4.1-nano",
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

gpt4o_mini = ChatOpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    model="openai/gpt-4o-mini",
    temperature=0,
    verbose=True
)

# ===================================================================================================== #
#                                    LangChain LLMs a serem usados pelos agentes                              #
# ===================================================================================================== #



# Função para realizar uma chamada LLM via LiteLLM
def chamar_llm(
    model: str,
    system_content: str = "",
    user_content: str = "",
    messages: list[dict[str, str]] | None = None,
    **kwargs: Any,
) -> str:

    if messages is None:
        if not system_content or not user_content:
            raise ValueError("Você deve fornecer system_content e user_content")
        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_content},
        ]

    response = completion(model=model, messages=messages, **kwargs)

    content_str = response["choices"][0]["message"]["content"]
    return content_str 