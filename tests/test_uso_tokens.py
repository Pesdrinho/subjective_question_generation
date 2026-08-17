"""
Testes da medição de consumo de token.

O número existe para sustentar a comparação entre modelos da Fase 9 e a
projeção de custo do doc 06. Uma medição que zera em silêncio quando o
provedor não devolve `usage` é pior que nenhuma — vira "custo zero" no
relatório.
"""

from __future__ import annotations

import asyncio

import pytest

from subjective_question_generation.utils.uso_tokens import (
    iniciar_medicao,
    invocar_com_medicao,
    medidor_atual,
)

pytestmark = pytest.mark.unit


class _Resposta:
    def __init__(self, usage_metadata=None, response_metadata=None):
        self.content = "conteúdo qualquer"
        if usage_metadata is not None:
            self.usage_metadata = usage_metadata
        if response_metadata is not None:
            self.response_metadata = response_metadata


class _LlmFalso:
    model_name = "modelo/de-teste"

    def __init__(self, resposta):
        self._resposta = resposta
        self.chamadas = 0

    def invoke(self, prompt):
        self.chamadas += 1
        return self._resposta


class TestExtracaoDeUso:
    def test_le_usage_metadata(self):
        iniciar_medicao()
        llm = _LlmFalso(_Resposta(usage_metadata={"input_tokens": 1200, "output_tokens": 340}))

        invocar_com_medicao(llm, "prompt", "gerar_resposta")

        medidor = medidor_atual()
        assert medidor.tokens_entrada == 1200
        assert medidor.tokens_saida == 340
        assert medidor.tokens_total == 1540

    def test_cai_para_response_metadata_quando_usage_metadata_falta(self):
        """O OpenRouter oscila entre os dois campos conforme o modelo roteado."""
        iniciar_medicao()
        llm = _LlmFalso(
            _Resposta(response_metadata={"token_usage": {"prompt_tokens": 900, "completion_tokens": 120}})
        )

        invocar_com_medicao(llm, "prompt", "gerar_perguntas")

        assert medidor_atual().tokens_total == 1020

    def test_provedor_sem_contagem_nao_quebra_e_nao_inventa(self):
        iniciar_medicao()
        llm = _LlmFalso(_Resposta())

        resposta = invocar_com_medicao(llm, "prompt", "gerar_quesitos")

        assert resposta.content == "conteúdo qualquer"
        assert medidor_atual().tokens_total == 0

    def test_resposta_passa_intacta(self):
        """Quem chama continua lendo .content — a medição é transparente."""
        iniciar_medicao()
        alvo = _Resposta(usage_metadata={"input_tokens": 5, "output_tokens": 5})
        llm = _LlmFalso(alvo)

        assert invocar_com_medicao(llm, "p", "etapa") is alvo


class TestAgregacao:
    def test_soma_por_etapa(self):
        medidor = iniciar_medicao()
        for etapa, entrada, saida in [
            ("gerar_texto_apoio", 1000, 800),
            ("gerar_perguntas", 1500, 200),
            ("gerar_resposta", 3000, 1200),
        ]:
            invocar_com_medicao(
                _LlmFalso(_Resposta(usage_metadata={"input_tokens": entrada, "output_tokens": saida})),
                "p",
                etapa,
            )

        resumo = medidor.resumo()
        assert resumo["chamadas"] == 3
        assert resumo["tokens_entrada"] == 5500
        assert resumo["tokens_saida"] == 2200
        assert resumo["tokens_total"] == 7700
        assert [e["etapa"] for e in resumo["por_etapa"]] == [
            "gerar_texto_apoio",
            "gerar_perguntas",
            "gerar_resposta",
        ]

    def test_medicao_sem_iniciar_nao_explode(self):
        """
        Um nó chamado fora do fluxo (teste isolado, script) não pode quebrar
        por falta do acumulador.
        """
        import contextvars

        def _sem_medidor():
            llm = _LlmFalso(_Resposta(usage_metadata={"input_tokens": 10, "output_tokens": 2}))
            assert invocar_com_medicao(llm, "p", "etapa").content

        contextvars.copy_context().run(_sem_medidor)


class TestIsolamentoEntreExecucoes:
    async def test_duas_execucoes_concorrentes_nao_se_misturam(self):
        """
        O state_tracker usa singleton de módulo e por isso embaralha duas
        gerações concorrentes. A contabilidade de token não pode repetir isso —
        a API já permite duas gerações em voo.
        """

        async def executar(entrada: int) -> int:
            iniciar_medicao()
            await asyncio.sleep(0)  # força intercalação real entre as tarefas
            invocar_com_medicao(
                _LlmFalso(_Resposta(usage_metadata={"input_tokens": entrada, "output_tokens": 0})),
                "p",
                "etapa",
            )
            await asyncio.sleep(0)
            return medidor_atual().tokens_total

        a, b = await asyncio.gather(executar(100), executar(999))

        assert (a, b) == (100, 999)
