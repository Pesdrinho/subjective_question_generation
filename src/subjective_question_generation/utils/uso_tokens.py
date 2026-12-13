"""
Medição de consumo de token por execução.

Até aqui o campo `tokens_utilizados` do resultado final ficava `None` em toda
saída do repositório, e não havia como responder quanto custa uma geração —
nem comparar modelos por custo, que é a decisão da Fase 9.
O OpenRouter devolve `usage` em toda resposta; o LangChain o expõe em
`AIMessage.usage_metadata`. É uma linha por chamada.

## Por que ContextVar e não global de módulo

O `flow_logging.state_tracker` usa um singleton de módulo, e por isso duas
gerações concorrentes embaralham o rastro uma da outra. A API já permite duas
gerações em voo (`/gerar-questao-async` + executor), então repetir o padrão
aqui garantiria contabilidade errada.

`ContextVar` sobrevive ao salto para nó síncrono do LangGraph, porque o
despacho para o executor passa por `copy_context().run` — o que também
significa que a escrita feita *dentro* do nó não volta para o contexto do
chamador. Por isso o acumulador é um objeto **mutável** guardado na variável:
o que se propaga é a referência, e a mutação é vista por quem a criou.
"""

from __future__ import annotations

import contextvars
from dataclasses import dataclass, field
from typing import Any

from loguru import logger


@dataclass
class ChamadaLLM:
    """Uma invocação de modelo."""

    etapa: str
    modelo: str
    tokens_entrada: int = 0
    tokens_saida: int = 0
    duracao_segundos: float = 0.0

    @property
    def tokens_total(self) -> int:
        return self.tokens_entrada + self.tokens_saida


@dataclass
class MedidorDeUso:
    """Acumulador de uma execução."""

    chamadas: list[ChamadaLLM] = field(default_factory=list)

    def registrar(self, chamada: ChamadaLLM) -> None:
        self.chamadas.append(chamada)

    @property
    def tokens_entrada(self) -> int:
        return sum(c.tokens_entrada for c in self.chamadas)

    @property
    def tokens_saida(self) -> int:
        return sum(c.tokens_saida for c in self.chamadas)

    @property
    def tokens_total(self) -> int:
        return self.tokens_entrada + self.tokens_saida

    def resumo(self) -> dict[str, Any]:
        """Forma que entra no JSON final e no harness de medição."""
        return {
            "chamadas": len(self.chamadas),
            "tokens_entrada": self.tokens_entrada,
            "tokens_saida": self.tokens_saida,
            "tokens_total": self.tokens_total,
            "por_etapa": [
                {
                    "etapa": c.etapa,
                    "modelo": c.modelo,
                    "tokens_entrada": c.tokens_entrada,
                    "tokens_saida": c.tokens_saida,
                    "duracao_segundos": round(c.duracao_segundos, 3),
                }
                for c in self.chamadas
            ],
        }


_medidor: contextvars.ContextVar[MedidorDeUso | None] = contextvars.ContextVar(
    "medidor_de_uso", default=None
)


def iniciar_medicao() -> MedidorDeUso:
    """Chamado uma vez no início da execução do fluxo."""
    medidor = MedidorDeUso()
    _medidor.set(medidor)
    return medidor


def medidor_atual() -> MedidorDeUso | None:
    return _medidor.get()


def _extrair_uso(resposta: Any) -> tuple[int, int]:
    """
    Lê a contagem de tokens da resposta do LangChain.

    `usage_metadata` é o caminho canônico. `response_metadata['token_usage']` é
    o fallback para provedores que não preenchem o primeiro — o OpenRouter
    oscila entre os dois conforme o modelo roteado.
    """
    uso = getattr(resposta, "usage_metadata", None) or {}
    entrada = uso.get("input_tokens")
    saida = uso.get("output_tokens")

    if entrada is None and saida is None:
        bruto = (getattr(resposta, "response_metadata", None) or {}).get("token_usage", {})
        entrada = bruto.get("prompt_tokens")
        saida = bruto.get("completion_tokens")

    return int(entrada or 0), int(saida or 0)


def _registrar_uso(llm: Any, resposta: Any, etapa: str, duracao: float, modelo: str | None) -> None:
    """Contabiliza uma resposta no medidor da execução. Nunca levanta."""
    try:
        entrada, saida = _extrair_uso(resposta)
        medidor = medidor_atual()
        if medidor is not None:
            medidor.registrar(
                ChamadaLLM(
                    etapa=etapa,
                    modelo=modelo
                    or getattr(llm, "model_name", None)
                    or str(getattr(llm, "model", "desconhecido")),
                    tokens_entrada=entrada,
                    tokens_saida=saida,
                    duracao_segundos=duracao,
                )
            )
        if entrada or saida:
            logger.info(f"🪙 [{etapa}] {entrada} entrada + {saida} saída = {entrada + saida} tokens · {duracao:.1f}s")
        else:
            # Nem todo modelo roteado pelo OpenRouter devolve `usage`. Registrar
            # a lacuna evita que ela vire "custo zero" no relatório.
            logger.warning(f"🪙 [{etapa}] provedor não devolveu contagem de tokens · {duracao:.1f}s")
    except Exception as e:
        logger.warning(f"⚠️ Falha ao contabilizar tokens em {etapa}: {e}")


def invocar_com_medicao(llm: Any, prompt: Any, etapa: str) -> Any:
    """
    Invoca o modelo e contabiliza o consumo.

    Devolve a resposta intacta: quem chama continua lendo `.content`. A medição
    nunca pode derrubar a geração — se a contagem falhar, a resposta passa e o
    problema fica no log.
    """
    import time

    inicio = time.time()
    resposta = llm.invoke(prompt)
    _registrar_uso(llm, resposta, etapa, time.time() - inicio, None)
    return resposta


async def ainvocar_com_medicao(
    llm: Any, entrada: Any, etapa: str, *, modelo: str | None = None
) -> Any:
    """
    Versão assíncrona de `invocar_com_medicao`.

    `modelo` existe porque um modelo com ferramentas acopladas (`bind_tools`)
    é um `RunnableBinding`, que nem sempre expõe o nome do modelo subjacente.
    """
    import time

    inicio = time.time()
    resposta = await llm.ainvoke(entrada)
    _registrar_uso(llm, resposta, etapa, time.time() - inicio, modelo)
    return resposta
