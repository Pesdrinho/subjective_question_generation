"""
Testes da política de repetição dos nós gerativos.

O que importa aqui é a *discriminação*: uma política que repete tudo queima
cota em erro definitivo, e uma que não repete nada devolve o problema que ela
existe para resolver. Ver docs/tranferencia-subjetivas/03-integracao-langgraph.md §4.0.
"""

from __future__ import annotations

import pytest

from subjective_question_generation.flow.resiliencia import (
    POLITICA_GERACAO,
    erro_transitorio,
)


class _RespostaFalsa:
    def __init__(self, status_code: int) -> None:
        self.status_code = status_code


class _ErroDeApi(Exception):
    """Imita a forma de openai.APIStatusError: exceção com .response.status_code."""

    def __init__(self, mensagem: str, status_code: int) -> None:
        super().__init__(mensagem)
        self.response = _RespostaFalsa(status_code)


pytestmark = pytest.mark.unit


class TestClassificacaoPorCodigoHttp:
    def test_400_nao_repete(self):
        """
        Incompatibilidade de contrato entre payload e modelo: a segunda
        tentativa devolve exatamente o mesmo 400. Foi assim que a troca de
        modelo falhou no serviço oral.
        """
        assert erro_transitorio(_ErroDeApi("invalid_request_error", 400)) is False

    @pytest.mark.parametrize("codigo", [401, 403, 404, 422])
    def test_demais_4xx_nao_repetem(self, codigo):
        assert erro_transitorio(_ErroDeApi("client error", codigo)) is False

    def test_429_repete(self):
        """Limite de taxa é sobre ritmo, não sobre conteúdo — esperar resolve."""
        assert erro_transitorio(_ErroDeApi("rate limit exceeded", 429)) is True

    @pytest.mark.parametrize("codigo", [500, 502, 503, 529])
    def test_5xx_repete(self, codigo):
        assert erro_transitorio(_ErroDeApi("provider error", codigo)) is True

    def test_status_code_direto_na_excecao_tambem_vale(self):
        """Nem todo cliente aninha o código em .response."""
        erro = Exception("falhou")
        erro.status_code = 503
        assert erro_transitorio(erro) is True


class TestClassificacaoPorMensagem:
    def test_resposta_vazia_repete(self):
        """
        200 com conteúdo vazio é a falha mais comum dos modelos com raciocínio
        interno. As etapas levantam ValueError, que o default_retry_on do
        LangGraph classifica como definitivo — por isso a marca é necessária.
        """
        assert erro_transitorio(ValueError("Invalid response from LLM: None or empty")) is True

    def test_chave_invalida_nao_repete(self):
        assert erro_transitorio(Exception("Invalid API key provided")) is False

    def test_cota_esgotada_nao_repete(self):
        assert erro_transitorio(Exception("insufficient_quota")) is False


class TestFallbackParaOLangGraph:
    def test_erro_de_programacao_nao_repete(self):
        """
        RuntimeError é como as etapas sinalizam conteúdo insuficiente (texto de
        apoio curto demais, por exemplo). É defeito de conteúdo, não do
        provedor: repetir não conserta.
        """
        assert erro_transitorio(RuntimeError("Falha ao gerar texto de apoio")) is False

    def test_erro_desconhecido_repete(self):
        """Na dúvida, o default do LangGraph repete."""

        class ErroDesconhecido(Exception):
            pass

        assert erro_transitorio(ErroDesconhecido("algo estranho")) is True


class TestPoliticaAplicadaAoGrafo:
    def test_politica_tem_os_parametros_esperados(self):
        assert POLITICA_GERACAO.max_attempts == 3
        assert POLITICA_GERACAO.retry_on is erro_transitorio
        assert POLITICA_GERACAO.jitter is True

    def test_apenas_os_nos_de_llm_tem_politica(self):
        """
        Se a política vazasse para os nós determinísticos, uma questão sem dado
        obrigatório seria tentada três vezes antes de falhar do mesmo jeito.
        """
        from subjective_question_generation.flow.questao_flow import get_questao_graph

        grafo = get_questao_graph()
        com_retry = {
            nome
            for nome, no in grafo.nodes.items()
            if getattr(no, "retry_policy", None)
        }
        assert com_retry == {
            "gerar_texto_apoio",
            "gerar_perguntas",
            "gerar_resposta",
            "gerar_quesitos",
        }


class TestComportamentoRealDoLangGraph:
    """
    Verificação de que o LangGraph honra a política — configurar o
    `retry_policy` e conferir que ele está lá não prova que ele age.
    """

    def _grafo_de_uma_etapa(self, acao):
        from langgraph.graph import END, StateGraph
        from langgraph.types import RetryPolicy
        from typing_extensions import TypedDict

        class Estado(TypedDict):
            tentativas: int

        # Mesmo classificador da política de produção, sem a espera: o que se
        # quer provar é que o LangGraph consulta `retry_on`, não que ele sabe
        # aplicar backoff. Os parâmetros de tempo já são verificados em
        # TestPoliticaAplicadaAoGrafo.
        politica_rapida = POLITICA_GERACAO._replace(
            initial_interval=0.01, max_interval=0.02, jitter=False
        )
        assert isinstance(politica_rapida, RetryPolicy)

        workflow = StateGraph(Estado)
        workflow.add_node("etapa", acao, retry_policy=politica_rapida)
        workflow.set_entry_point("etapa")
        workflow.add_edge("etapa", END)
        return workflow.compile()

    def test_falha_transitoria_e_repetida_ate_ter_sucesso(self):
        chamadas = {"n": 0}

        def acao(estado):
            chamadas["n"] += 1
            if chamadas["n"] < 3:
                raise ValueError("Invalid response from LLM: None or empty")
            return {"tentativas": chamadas["n"]}

        resultado = self._grafo_de_uma_etapa(acao).invoke({"tentativas": 0})

        assert chamadas["n"] == 3
        assert resultado["tentativas"] == 3

    def test_erro_permanente_falha_na_primeira_tentativa(self):
        """Sem isto, um 400 queimaria três chamadas para o mesmo desfecho."""
        chamadas = {"n": 0}

        def acao(estado):
            chamadas["n"] += 1
            raise _ErroDeApi("invalid_request_error", 400)

        with pytest.raises(_ErroDeApi):
            self._grafo_de_uma_etapa(acao).invoke({"tentativas": 0})

        assert chamadas["n"] == 1
