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
from loguru import logger

# Carregar variáveis de ambiente
load_dotenv()

# ===================================================================================================== #
#                                    LLMs LangChain (Principais)                                       #
# ===================================================================================================== #

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class _LLMPreguicoso:
    """
    Constrói o `ChatOpenAI` no primeiro uso, não no import do módulo.

    Antes os dois modelos eram instanciados em tempo de import, passando
    `os.getenv("OPENROUTER_API_KEY")` — que é `None` quando a variável não está
    no ambiente. O `ChatOpenAI` então procura `OPENAI_API_KEY` e levanta
    `OpenAIError: Missing credentials`.

    Consequência: **importar o pacote exigia credencial**. A suíte não rodava
    em CI, nem em nenhum ambiente sem `.env` — o que foi descoberto justamente
    ao rodar os testes dentro da imagem Docker, em 18/08/2026.

    Efeito colateral de módulo que depende de segredo é armadilha: quebra longe
    de onde foi causado, e com mensagem que aponta para a chave errada.

    O proxy delega tudo ao objeto real, então quem chama continua escrevendo
    `gemini_flash.invoke(...)` sem saber que há indireção.
    """

    def __init__(self, *, override_env: str | None = None, **kwargs: Any) -> None:
        object.__setattr__(self, "_kwargs", kwargs)
        object.__setattr__(self, "_override_env", override_env)
        object.__setattr__(self, "_real", None)

    def _obter(self) -> ChatOpenAI:
        real = object.__getattribute__(self, "_real")
        if real is None:
            kwargs = dict(object.__getattribute__(self, "_kwargs"))
            chave = os.getenv("OPENROUTER_API_KEY")
            if not chave:
                raise RuntimeError(
                    "OPENROUTER_API_KEY não configurada — nenhum modelo pode ser "
                    "chamado. Todo acesso a modelo deste serviço passa pelo "
                    "OpenRouter, inclusive embeddings."
                )

            # Troca de modelo por variável de ambiente.
            #
            # O doc 06 §7 diz que "a troca é uma linha de configuração"; sem
            # isto, era uma linha de **código**, e comparar candidatos exigia
            # editar o módulo entre execuções — que é como se compara errado,
            # porque a edição não fica no rastro da medição.
            #
            # Lido aqui, e não no import, para que valha a mesma preguiça: quem
            # define a variável antes da primeira chamada é atendido.
            override_env = object.__getattribute__(self, "_override_env")
            override = os.getenv(override_env, "").strip() if override_env else ""
            if override:
                logger.info(f"🔀 {override_env}={override} (padrão: {kwargs.get('model')})")
                kwargs["model"] = override

            real = ChatOpenAI(api_key=chave, base_url=OPENROUTER_BASE_URL, **kwargs)
            object.__setattr__(self, "_real", real)
        return real

    def invoke(self, *args: Any, **kwargs: Any) -> Any:
        return self._obter().invoke(*args, **kwargs)

    async def ainvoke(self, *args: Any, **kwargs: Any) -> Any:
        return await self._obter().ainvoke(*args, **kwargs)

    def __getattr__(self, nome: str) -> Any:
        # Só chamado para o que a classe não define; `_kwargs` e `_real` são
        # lidos por `object.__getattribute__` e não passam por aqui.
        return getattr(self._obter(), nome)


# Gemini Flash via OpenRouter (modelo principal para geração)
# Teto de saída por chamada.
#
# Sem isto vale o teto do modelo — 65.536 no Gemini 3 Flash —, e o OpenRouter
# **reserva crédito para o pior caso a cada chamada**. Em 18/08/2026 isso
# interrompeu um lote de medição no meio:
#
#     402 — You requested up to 65536 tokens, but can only afford 62361
#
# Havia saldo de sobra para o que a geração de fato consome; o que faltava era
# saldo para a reserva. Três execuções se perderam por isso.
#
# 16.384 é escolhido sobre medição, não por gosto: a maior geração INTEIRA já
# observada somou 14.762 tokens de saída (claude-sonnet-5, recurso
# extraordinário, 20/08/2026) distribuídos em cinco chamadas — nenhuma chamada
# isolada chega perto do teto, e ele reduz a reserva em 4×. Ajustável por
# ambiente para quem trocar por um modelo mais verboso.
MAX_TOKENS_GERACAO = int(os.getenv("LLM_MAX_TOKENS_GERACAO", "16384"))

gemini_flash = _LLMPreguicoso(
    override_env="LLM_MODEL_GERACAO",
    model="google/gemini-3-flash-preview",
    max_tokens=MAX_TOKENS_GERACAO,
    temperature=0.5,
    request_timeout=120,
    verbose=True,
)

# Gemini Flash Thinking via OpenRouter
gemini_flash_thinking = _LLMPreguicoso(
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