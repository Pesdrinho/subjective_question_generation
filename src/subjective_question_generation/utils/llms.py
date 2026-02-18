"""
Módulo de configuração e utilitários para LLMs.

Este módulo centraliza as configurações e funções utilitárias
para interação com diferentes modelos de linguagem.

VERSÃO 2.0 - Sem CrewAI, apenas LangChain
"""

import os
from dotenv import load_dotenv
from typing import Any, Optional

# LangChain LLMs
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI

# Carregar variáveis de ambiente
load_dotenv()

# ===================================================================================================== #
#                                    LLMs LangChain (Principais)                                       #
# ===================================================================================================== #

# Gemini Flash via OpenRouter (modelo principal para geração)
gemini_flash = ChatOpenAI(
    openai_api_key=os.getenv("OPENROUTER_API_KEY"),
    openai_api_base="https://openrouter.ai/api/v1",
    model="google/gemini-3-flash-preview",
    temperature=0,
    verbose=True
)

# Grok 4.1 via OpenRouter
grok_4_1 = ChatOpenAI(
    openai_api_key=os.getenv("OPENROUTER_API_KEY"),
    openai_api_base="https://openrouter.ai/api/v1",
    model="x-ai/grok-4.1-fast",
    temperature=0,
    verbose=True
)

# GPT-4o Mini via OpenRouter
gpt4o_mini = ChatOpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    model="openai/gpt-4o-mini",
    temperature=0,
    verbose=True
)

# DeepSeek Chat via OpenRouter
deepseek_chat = ChatOpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    model="deepseek/deepseek-chat-v3-0324:free",
    temperature=0,
    verbose=True
)

# Gemini Pro via OpenRouter
gemini_pro = ChatOpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    model="google/gemini-2.5-pro-exp-03-25:free",
    temperature=0,
    verbose=True
)

# Gemini Flash Thinking via OpenRouter
gemini_flash_thinking = ChatOpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    model="google/gemini-2.5-flash:thinking",
    temperature=0,
    verbose=True
)

# GPT-4.1 Nano via OpenRouter
gpt4_1_nano = ChatOpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    model="openai/gpt-4.1-nano",
    temperature=0,
    verbose=True
)

# ===================================================================================================== #
#                                    Função utilitária para chamada LLM                                #
# ===================================================================================================== #

def chamar_llm(
    model: str,
    system_content: str = "",
    user_content: str = "",
    messages: Optional[list[dict[str, str]]] = None,
    **kwargs: Any,
) -> str:
    """
    Realiza uma chamada LLM usando LangChain.
    
    Args:
        model: Nome do modelo (compatível com OpenRouter)
        system_content: Conteúdo do prompt de sistema
        user_content: Conteúdo do prompt do usuário
        messages: Lista de mensagens alternativa
        **kwargs: Argumentos adicionais
        
    Returns:
        str: Resposta do modelo
    """
    # Criar cliente dinâmico para o modelo especificado
    llm = ChatOpenAI(
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
        model=model,
        temperature=kwargs.get("temperature", 0),
    )
    
    # Construir mensagens
    from langchain_core.messages import SystemMessage, HumanMessage
    
    if messages is None:
        if not system_content or not user_content:
            raise ValueError("Você deve fornecer system_content e user_content")
        langchain_messages = [
            SystemMessage(content=system_content),
            HumanMessage(content=user_content),
        ]
    else:
        langchain_messages = []
        for msg in messages:
            if msg["role"] == "system":
                langchain_messages.append(SystemMessage(content=msg["content"]))
            elif msg["role"] == "user":
                langchain_messages.append(HumanMessage(content=msg["content"]))
            # Ignorar outros roles por enquanto
    
    # Invocar modelo
    response = llm.invoke(langchain_messages)
    
    return response.content