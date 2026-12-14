"""
Explicação do espelho: etapa só de peça e parecer.

Trava cinco coisas: o roteamento (padrão não passa pela etapa), o laço de
ferramentas com teto, a degradação quando a ferramenta falha, o encanamento
do campo até a `QuestaoJuridica` e a saída em texto puro (sem Markdown).
"""

from __future__ import annotations

import importlib
from typing import Any

import pytest
from langchain_core.messages import AIMessage

from subjective_question_generation.models.schemas import (
    FlowState,
    QuestaoJuridica,
    TipoPeca,
    TipoQuestao,
)
from subjective_question_generation.question_config.explicacao_espelho import (
    INSTRUCAO_FECHAMENTO,
    NOME_FERRAMENTA_LEI,
    montar_prompt_explicacao,
)

pytestmark = pytest.mark.unit

# O `__init__` de `etapas` reexporta a função com o mesmo nome do módulo, então
# `from ...etapas import gerar_explicacao_espelho` traz a função, não o módulo.
etapa = importlib.import_module(
    "subjective_question_generation.flow.etapas.gerar_explicacao_espelho"
)

EXPLICACAO = (
    "VISÃO GERAL\n\nTexto.\n\n"
    "EXPLICAÇÃO PONTO A PONTO\n\n1. Cabimento\n\nO que o espelho diz: ...\n\nPor que: ..."
)


def _estado(**over: Any) -> FlowState:
    dados: dict[str, Any] = {
        "disciplina": "Direito Civil",
        "tipo_questao": TipoQuestao.PECA,
        "tipo_peca": TipoPeca.APELACAO,
        "texto_apoio": "Sentença julgou improcedente o pedido {com chaves}.",
        "perguntas": ["Redija a peça cabível."],
        "padrao_resposta": "EXCELENTÍSSIMO SENHOR JUIZ... apelação, art. 1.009 do CPC.",
        "material_pesquisado": "Material {x} pesquisado.",
        "contexto_legislacao": "LEGISLAÇÃO — Lei 13.105/2015 art. 1009",
    }
    dados.update(over)
    return FlowState(**dados)


class _LLMFalso:
    """Devolve respostas roteirizadas e registra o que recebeu."""

    def __init__(self, respostas: list[AIMessage]):
        self.respostas = list(respostas)
        self.recebido: list[list] = []
        self.tool_choice: list[Any] = []

    def bind_tools(self, ferramentas, tool_choice=None):
        llm = self

        class _Vinculado:
            async def ainvoke(self, mensagens):
                llm.tool_choice.append(tool_choice)
                llm.recebido.append(list(mensagens))
                return llm.respostas.pop(0)

        return _Vinculado()


def _chamada(nome: str, args: dict, id_: str) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": nome, "args": args, "id": id_}])


@pytest.fixture
def sem_rede(monkeypatch):
    """Substitui as fontes oficiais por respostas fixas."""

    async def consultar(senado, planalto, referencia, artigo=""):
        if "inexistente" in referencia:
            raise RuntimeError("norma não reconhecida")
        return {"norma": referencia, "artigo": artigo, "texto": "Art. X texto oficial."}

    monkeypatch.setattr(etapa, "consultar_legislacao", consultar)
    monkeypatch.setattr(etapa, "formatar_norma", lambda d: f"TEXTO OFICIAL {d['norma']} {d['texto']}")


class TestRoteamento:
    @pytest.mark.parametrize(
        "tipo, esperado",
        [(TipoQuestao.PECA, True), (TipoQuestao.PARECER, True), (TipoQuestao.PADRAO, False)],
    )
    def test_so_peca_e_parecer(self, tipo, esperado):
        assert etapa.precisa_de_explicacao(_estado(tipo_questao=tipo)) is esperado

    def test_interruptor_desliga(self, monkeypatch):
        monkeypatch.setenv("EXPLICACAO_ESPELHO_HABILITADA", "false")
        assert etapa.precisa_de_explicacao(_estado()) is False

    def test_aceita_estado_em_dict(self):
        assert etapa.precisa_de_explicacao({"tipo_questao": "parecer"}) is True

    def test_grafo_tem_desvio_condicional(self):
        from subjective_question_generation.flow.questao_flow import (
            get_questao_graph,
            rota_apos_gates,
        )

        arestas = {(e.source, e.target) for e in get_questao_graph().get_graph().edges}
        assert ("avaliar_gates", "gerar_explicacao_espelho") in arestas
        assert ("avaliar_gates", "formatar_questao") in arestas
        assert ("gerar_explicacao_espelho", "formatar_questao") in arestas
        assert rota_apos_gates(_estado(tipo_questao=TipoQuestao.PADRAO)) == "formatar_questao"
        assert rota_apos_gates(_estado()) == "gerar_explicacao_espelho"


class TestPrompt:
    def test_chaves_no_conteudo_nao_quebram(self):
        prompt = montar_prompt_explicacao(
            tipo_questao=TipoQuestao.PARECER,
            tipo_peca=None,
            disciplina="Direito Administrativo",
            texto_apoio="caso {x}",
            perguntas=["(a) item {y}"],
            padrao_resposta="espelho {z}",
            bloco_evidencia="bloco {w}",
        )
        for trecho in ("caso {x}", "item {y}", "espelho {z}", "bloco {w}", "PARECER"):
            assert trecho in prompt

    def test_pede_texto_puro_com_as_secoes_na_ordem(self):
        prompt = montar_prompt_explicacao(
            tipo_questao=TipoQuestao.PECA,
            tipo_peca=TipoPeca.APELACAO,
            disciplina="Direito Civil",
            texto_apoio="caso",
            perguntas=["Redija a peça."],
            padrao_resposta="espelho",
            bloco_evidencia="bloco",
        )
        assert "TEXTO PURO" in prompt
        assert "## " not in prompt
        posicoes = [prompt.index(t) for t in etapa.TITULOS_SECOES]
        assert posicoes == sorted(posicoes)
        for rotulo in (
            "O que o espelho diz:",
            "Por que:",
            "Fundamento legal:",
            "Jurisprudência:",
            "Erros comuns:",
        ):
            assert rotulo in prompt
        assert "1.500 palavras" in prompt
        assert 'começando pela linha "VISÃO GERAL"' in prompt

    def test_fechamento_pede_texto_puro(self):
        assert "TEXTO PURO" in INSTRUCAO_FECHAMENTO
        assert '"VISÃO GERAL"' in INSTRUCAO_FECHAMENTO
        assert "## " not in INSTRUCAO_FECHAMENTO


class TestEtapa:
    async def test_sem_ferramenta_grava_explicacao(self, monkeypatch, sem_rede):
        llm = _LLMFalso([AIMessage(content="Claro, segue:\n" + EXPLICACAO)])
        monkeypatch.setattr(etapa, "gemini_flash", llm)
        state = _estado()

        await etapa.gerar_explicacao_espelho(state, log_results=False)

        # Preâmbulo descartado; o prompt leva espelho, material e legislação.
        assert state.explicacao_espelho == EXPLICACAO
        prompt = llm.recebido[0][0].content
        assert "art. 1.009 do CPC" in prompt
        assert "Material {x} pesquisado." in prompt
        assert "LEGISLAÇÃO — Lei 13.105/2015" in prompt

    async def test_laco_devolve_retorno_da_ferramenta(self, monkeypatch, sem_rede):
        llm = _LLMFalso(
            [
                _chamada(NOME_FERRAMENTA_LEI, {"referencia": "Lei 13.105/2015", "artigo": "1012"}, "c1"),
                AIMessage(content=EXPLICACAO),
            ]
        )
        monkeypatch.setattr(etapa, "gemini_flash", llm)
        state = _estado()

        await etapa.gerar_explicacao_espelho(state, log_results=False)

        assert state.explicacao_espelho == EXPLICACAO
        retorno = llm.recebido[1][-1]
        assert retorno.tool_call_id == "c1"
        assert "TEXTO OFICIAL Lei 13.105/2015" in retorno.content

    async def test_falha_de_ferramenta_vira_texto(self, monkeypatch, sem_rede):
        llm = _LLMFalso(
            [
                _chamada(NOME_FERRAMENTA_LEI, {"referencia": "Lei inexistente"}, "c1"),
                AIMessage(content=EXPLICACAO),
            ]
        )
        monkeypatch.setattr(etapa, "gemini_flash", llm)
        state = _estado()

        await etapa.gerar_explicacao_espelho(state, log_results=False)

        assert "apenas pela identificação" in llm.recebido[1][-1].content
        assert state.explicacao_espelho == EXPLICACAO

    async def test_orcamento_esgotado_forca_fechamento(self, monkeypatch, sem_rede):
        monkeypatch.setattr(etapa, "MAX_RODADAS_FERRAMENTAS", 2)
        chamada = {"referencia": "Lei 13.105/2015", "artigo": "1"}
        llm = _LLMFalso(
            [
                _chamada(NOME_FERRAMENTA_LEI, chamada, "c1"),
                _chamada(NOME_FERRAMENTA_LEI, chamada, "c2"),
                AIMessage(content=EXPLICACAO),
            ]
        )
        monkeypatch.setattr(etapa, "gemini_flash", llm)
        state = _estado()

        await etapa.gerar_explicacao_espelho(state, log_results=False)

        assert llm.tool_choice[-1] == "none"
        assert "limite de consultas" in llm.recebido[-1][-1].content.lower()
        assert state.explicacao_espelho == EXPLICACAO

    async def test_resposta_vazia_levanta_para_o_retry(self, monkeypatch, sem_rede):
        monkeypatch.setattr(etapa, "gemini_flash", _LLMFalso([AIMessage(content="  ")]))
        with pytest.raises(ValueError, match="resposta vazia"):
            await etapa.gerar_explicacao_espelho(_estado(), log_results=False)

    async def test_padrao_nao_chama_modelo(self, monkeypatch):
        llm = _LLMFalso([])
        monkeypatch.setattr(etapa, "gemini_flash", llm)
        state = _estado(tipo_questao=TipoQuestao.PADRAO, tipo_peca=None)

        await etapa.gerar_explicacao_espelho(state, log_results=False)

        assert state.explicacao_espelho is None
        assert llm.recebido == []


class TestEncanamento:
    def test_campo_declarado_no_estado_e_na_saida(self):
        """Chave não declarada é descartada em silêncio pelo LangGraph."""
        assert "explicacao_espelho" in FlowState.model_fields
        assert "explicacao_espelho" in QuestaoJuridica.model_fields

    def test_requisitos_e_round_trip(self):
        from subjective_question_generation.utils.state_helpers import (
            create_state_update,
            get_step_requirements,
        )

        assert get_step_requirements()["gerar_explicacao_espelho"]["saida"] == ["explicacao_espelho"]
        d = create_state_update(
            _estado(), {"explicacao_espelho": EXPLICACAO}, "gerar_explicacao_espelho"
        )
        assert FlowState(**d).explicacao_espelho == EXPLICACAO

    def test_formatacao_projeta_na_questao(self):
        import time

        from subjective_question_generation.flow.etapas.formatar_questao import formatar_questao
        from subjective_question_generation.question_config.prompt_selector import prompt_selector

        fixos, _ = prompt_selector.obter_quesitos_fixos(TipoQuestao.PECA, TipoPeca.APELACAO)
        state = _estado(
            explicacao_espelho=EXPLICACAO,
            quesitos_variaveis=[],
            quesitos_fixos_config=fixos,
            tempo_inicio=time.time(),
        )

        formatar_questao(state, log_results=False)

        assert state.questao_final.explicacao_espelho == EXPLICACAO
        assert state.questao_final.model_dump()["explicacao_espelho"] == EXPLICACAO


class TestArgumentosDaFerramenta:
    @pytest.mark.parametrize(
        "referencia, esperado",
        [
            ("CPC", "Lei 13.105/2015"),
            ("Código Civil", "Lei 10.406/2002"),
            ("CC/2002", "Lei 10.406/2002"),
            ("Lei 8.429/1992", "Lei 8.429/1992"),
            ("CF/88", "CF/88"),
        ],
    )
    def test_apelido_de_codigo_vira_numero_da_lei(self, referencia, esperado):
        assert etapa._normalizar_referencia(referencia) == esperado

    def test_artigos_agrupados_sao_separados_com_teto(self):
        assert etapa._separar_artigos("1009, 1010 e 1012") == ["1009", "1010", "1012"]
        assert etapa._separar_artigos("") == [""]
        assert len(etapa._separar_artigos("1, 2, 3, 4, 5, 6")) == etapa.MAX_ARTIGOS_POR_CHAMADA

    async def test_ferramenta_consulta_cada_artigo(self, monkeypatch):
        chamadas = []

        async def consultar(senado, planalto, referencia, artigo=""):
            chamadas.append((referencia, artigo))
            return {"norma": referencia, "artigo": artigo}

        monkeypatch.setattr(etapa, "consultar_legislacao", consultar)
        monkeypatch.setattr(etapa, "formatar_norma", lambda d: f"{d['norma']} art {d['artigo']}")
        lei = etapa._criar_ferramentas(None, None, "Direito Civil")[0]

        retorno = await lei.ainvoke({"referencia": "CPC", "artigo": "1009, 1010"})

        assert chamadas == [("Lei 13.105/2015", "1009"), ("Lei 13.105/2015", "1010")]
        assert "art 1009" in retorno and "art 1010" in retorno


class TestRobustez:
    async def test_argumento_invalido_volta_ao_modelo(self, monkeypatch, sem_rede):
        llm = _LLMFalso(
            [
                _chamada(NOME_FERRAMENTA_LEI, {"artigo": "1"}, "c1"),  # falta `referencia`
                AIMessage(content=EXPLICACAO),
            ]
        )
        monkeypatch.setattr(etapa, "gemini_flash", llm)
        state = _estado()

        await etapa.gerar_explicacao_espelho(state, log_results=False)

        assert "Erro ao chamar" in llm.recebido[1][-1].content
        assert state.explicacao_espelho == EXPLICACAO


class TestLimpezaTextoPuro:
    def test_preambulo_descartado(self):
        assert etapa._limpar_explicacao("Claro! Segue:\n\nVISÃO GERAL\n\nx") == "VISÃO GERAL\n\nx"

    def test_titulo_no_meio_da_frase_nao_e_secao(self):
        texto = "Esta visão geral do caso.\n\nVISÃO GERAL\n\nx"
        assert etapa._limpar_explicacao(texto) == "VISÃO GERAL\n\nx"
        sem_secao = "Texto que cita a VISÃO GERAL no meio."
        assert etapa._limpar_explicacao(sem_secao) == sem_secao

    def test_texto_puro_inalterado(self):
        assert etapa._limpar_explicacao(EXPLICACAO) == EXPLICACAO

    def test_markdown_vira_texto_puro(self):
        entrada = (
            "Claro, aqui está:\n\n"
            "## Visão geral\n"
            "A **apelação** é cabível, nos termos do `art. 1.009` do CPC.\n\n"
            "## Explicação ponto a ponto\n"
            "### 1. Endereçamento\n"
            "- **O que o espelho diz:** dirigida ao __juízo a quo__.\n"
            "* **Por que:** ver [Planalto](https://www.planalto.gov.br/l13105).\n"
            "> **Erros comuns:** endereçar ao tribunal.\n\n"
            "---\n\n"
            "## Fontes utilizadas\n"
            "| Norma | Origem |\n"
            "|---|---|\n"
            "| Lei 13.105/2015, art. 1.009 | [legislação verificada] |\n"
        )
        esperado = (
            "VISÃO GERAL\n"
            "A apelação é cabível, nos termos do art. 1.009 do CPC.\n\n"
            "EXPLICAÇÃO PONTO A PONTO\n"
            "1. Endereçamento\n"
            "O que o espelho diz: dirigida ao juízo a quo.\n"
            "Por que: ver Planalto (https://www.planalto.gov.br/l13105).\n"
            "Erros comuns: endereçar ao tribunal.\n\n"
            "FONTES UTILIZADAS\n"
            "Norma; Origem\n"
            "Lei 13.105/2015, art. 1.009; [legislação verificada]"
        )
        saida = etapa._limpar_explicacao(entrada)
        assert saida == esperado
        for marca in ("#", "**", "__", "`", "](", "|"):
            assert marca not in saida

    def test_titulo_em_outra_caixa_volta_a_forma_canonica(self):
        assert etapa._limpar_explicacao("**Visão geral:**\nx") == "VISÃO GERAL\nx"

    @pytest.mark.parametrize(
        "entrada, esperado",
        [
            ("art. 5º, *caput*, da CF", "art. 5º, caput, da CF"),
            ("art. 37, _caput_, da CF", "art. 37, caput, da CF"),
            ("multa de R$ 1.000* por dia", "multa de R$ 1.000* por dia"),
            ("2 * 3 = 6", "2 * 3 = 6"),
            ("campo ____ a preencher", "campo ____ a preencher"),
            ("consultar_legislacao_oficial", "consultar_legislacao_oficial"),
            ("1. Endereçamento", "1. Endereçamento"),
            ("Lei 8.429/1992 [material pesquisado]", "Lei 8.429/1992 [material pesquisado]"),
            ("(a) prazo em dobro", "(a) prazo em dobro"),
            ("2. Tempestividade - prazo de 15 dias", "2. Tempestividade - prazo de 15 dias"),
        ],
    )
    def test_conteudo_juridico_preservado(self, entrada, esperado):
        assert etapa._limpar_explicacao(entrada) == esperado
