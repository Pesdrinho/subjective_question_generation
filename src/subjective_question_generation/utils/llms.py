"""
Módulo de configuração e utilitários para LLMs.

Este módulo centraliza as configurações e funções utilitárias
para interação com diferentes modelos de linguagem.

VERSÃO 2.0 - Sem CrewAI, apenas LangChain
"""

import os
from typing import Any, Optional

from dotenv import load_dotenv

# LangChain LLMs
#
# Os dois modelos abaixo falam com o Gemini através do OpenRouter, que expõe
# API compatível com a da OpenAI — daí ChatOpenAI, e não ChatGoogleGenerativeAI.
# O import de langchain_google_genai existia aqui sem uso e foi removido junto
# com a dependência, que é pesada (arrasta google-genai e grpc).
from langchain_openai import ChatOpenAI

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
    temperature=0.5,
    request_timeout=120,
    verbose=True,
)

# Gemini Flash Thinking via OpenRouter
gemini_flash_thinking = ChatOpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    model="google/gemini-2.5-flash:thinking",
    temperature=0.5,
    request_timeout=120,
    verbose=True,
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
        temperature=kwargs.get("temperature", 0.7),
        max_tokens=kwargs.get("max_tokens", 4096),
        request_timeout=kwargs.get("request_timeout", 120),
    )
    
    # Construir mensagens
    from langchain_core.messages import HumanMessage, SystemMessage
    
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