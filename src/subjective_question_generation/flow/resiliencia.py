"""
Política de repetição dos nós gerativos do grafo.

Três de seis execuções do serviço oral em 10/08/2026 morreram por erro
transitório do provedor de LLM, cada uma perdendo uma geração inteira já paga
— pesquisa em fonte oficial inclusive. Como aqui a evidência é congelada antes
da geração, repetir um nó é barato e não fabrica conteúdo novo: a segunda
tentativa deriva exatamente do mesmo material.

O LangGraph aceita política de repetição por nó, com classificação customizável
de erro (`langgraph.types.RetryPolicy`). Não é preciso escrever módulo de retry
à mão, como foi no serviço oral.

Ver docs/tranferencia-subjetivas/03-integracao-langgraph.md §4.0.
"""

from __future__ import annotations

from langgraph.types import RetryPolicy, default_retry_on
from loguru import logger

# Marcas de erro que NÃO adiantam repetir: a segunda tentativa produz a mesma
# resposta. HTTP 400 é incompatibilidade de contrato entre o payload e o
# modelo, e foi assim que a troca de modelo falhou no serviço oral.
#
# Precisa ser tratado explicitamente porque `default_retry_on` devolve True
# para qualquer exceção fora da lista de erros de programação — e
# `openai.BadRequestError` não está nessa lista. Sem isto, um 400 seria
# repetido três vezes, sempre com o mesmo desfecho.
_MARCAS_PERMANENTES = (
    "bad request",
    "invalid_request_error",
    "unsupported",
    "model_not_found",
    "authentication",
    "invalid api key",
    "insufficient_quota",
)

# 200 com conteúdo vazio é a falha mais comum dos modelos com raciocínio
# interno. Não é erro de rede, e por isso `default_retry_on` não a pega: as
# etapas levantam ValueError/RuntimeError, que ele classifica como definitivo.
_MARCAS_TRANSITORIAS = (
    "none or empty",
    "invalid response from llm",
    "resposta vazia",
    "empty response",
    "overloaded",
    "rate limit",
    "timeout",
    "temporarily unavailable",
    "service unavailable",
)


def _codigo_http(exc: BaseException) -> int | None:
    """Extrai o status HTTP quando o cliente o expõe, sem depender do texto."""
    for atributo in ("status_code", "http_status"):
        codigo = getattr(exc, atributo, None)
        if isinstance(codigo, int):
            return codigo

    resposta = getattr(exc, "response", None)
    codigo = getattr(resposta, "status_code", None)
    return codigo if isinstance(codigo, int) else None


def erro_transitorio(exc: BaseException) -> bool:
    """
    Uma nova tentativa tem chance de mudar o desfecho?

    Registra cada decisão. Retry silencioso esconde provedor degradando, que é
    justamente o dado necessário para decidir se um modelo serve — e a
    comparação entre modelos da Fase 9 depende dele.
    """
    mensagem = str(exc).lower()
    codigo = _codigo_http(exc)

    if codigo is not None:
        # 4xx é problema do pedido e volta idêntico; 429 é a exceção, porque é
        # sobre ritmo, não sobre conteúdo.
        if codigo == 429:
            decisao, motivo = True, f"HTTP {codigo} (limite de taxa)"
        elif 400 <= codigo < 500:
            decisao, motivo = False, f"HTTP {codigo} (pedido inválido)"
        elif codigo >= 500:
            decisao, motivo = True, f"HTTP {codigo} (falha do provedor)"
        else:
            decisao, motivo = default_retry_on(exc), f"HTTP {codigo}"
    elif any(marca in mensagem for marca in _MARCAS_PERMANENTES):
        decisao, motivo = False, "erro permanente reconhecido pela mensagem"
    elif any(marca in mensagem for marca in _MARCAS_TRANSITORIAS):
        decisao, motivo = True, "falha transitória reconhecida pela mensagem"
    else:
        decisao, motivo = default_retry_on(exc), "classificação padrão do LangGraph"

    if decisao:
        logger.warning(
            f"🔁 Repetindo após {type(exc).__name__}: {motivo} — {str(exc)[:200]}"
        )
    else:
        logger.error(
            f"🛑 Sem repetição após {type(exc).__name__}: {motivo} — {str(exc)[:200]}"
        )
    return decisao


# Aplicada apenas aos nós que chamam LLM. Os determinísticos
# (`carregar_inputs`, `selecionar_prompts`, `formatar_questao`) falham por
# dados faltando, e repetir não traz o dado de volta.
POLITICA_GERACAO = RetryPolicy(
    max_attempts=3,
    initial_interval=2.0,
    backoff_factor=2.0,
    max_interval=30.0,
    jitter=True,
    retry_on=erro_transitorio,
)
