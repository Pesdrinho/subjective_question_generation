"""
Testes da degradação da etapa de pesquisa contextual.

Até 2026-08-17 esta etapa re-levantava a exceção, e o `run_flow` a convertia em
`FlowResult(status="error")` — ou seja, uma instabilidade do Supabase
descartava a geração inteira. A partir da Fase 4 descartaria também a pesquisa
em fonte oficial, que é paga e tem cota diária.

O que se exige agora é degradar **sem virar silêncio**.
"""

from __future__ import annotations

import pytest

from subjective_question_generation.flow.etapas.realizar_pesquisa import realizar_pesquisa
from subjective_question_generation.models.schemas import FlowState, TipoQuestao

pytestmark = pytest.mark.unit


@pytest.fixture
def estado():
    return FlowState(disciplina="Direito Civil", tipo_questao=TipoQuestao.PADRAO)


def _modulo():
    """
    `import ...etapas.realizar_pesquisa as m` devolveria a FUNÇÃO, não o
    módulo: `etapas/__init__.py` faz `from .realizar_pesquisa import
    realizar_pesquisa` e com isso rebinda o atributo homônimo do pacote.
    """
    import importlib

    return importlib.import_module(
        "subjective_question_generation.flow.etapas.realizar_pesquisa"
    )


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    """
    A busca web é incondicional nesta etapa. Sem neutralizá-la, todo teste
    daqui bate no Serper de verdade — lento, dependente de chave e de rede.

    A etapa importa `web_search_tool` de dentro da função, então substituir o
    atributo do módulo basta. `importlib` de novo porque `tools/__init__.py`
    reexporta o nome e sombreia o módulo.
    """
    import importlib

    modulo_web = importlib.import_module(
        "subjective_question_generation.tools.web_search_tool"
    )

    class _BuscaFalsa:
        @staticmethod
        def invoke(*_a, **_k):
            return "Nenhum resultado encontrado"

    monkeypatch.setattr(modulo_web, "web_search_tool", _BuscaFalsa)


def _quebrar_busca_vetorial(monkeypatch, excecao):
    """
    Faz a busca vetorial falhar.

    O alvo é `_construir_query_otimizada`, chamada dentro do `try` da busca
    vetorial — que é o tratamento que de fato dispara quando o Supabase está
    instável. O `except` externo da etapa é praticamente inalcançável.
    """

    def explode(*_args, **_kwargs):
        raise excecao

    monkeypatch.setattr(_modulo(), "_construir_query_otimizada", explode)


class TestFalhaNaoDerrubaOFluxo:
    def test_nao_levanta(self, estado, monkeypatch):
        _quebrar_busca_vetorial(monkeypatch, RuntimeError("supabase fora do ar"))

        realizar_pesquisa(estado, log_results=False)  # não deve levantar

        assert estado.current_step in {"research_failed", "research_completed"}

    def test_falha_fica_registrada(self, estado, monkeypatch):
        """Degradar não pode virar silêncio: a falha precisa ser auditável."""
        _quebrar_busca_vetorial(monkeypatch, RuntimeError("supabase fora do ar"))

        realizar_pesquisa(estado, log_results=False)

        assert "busca_vetorial" in estado.fontes_com_falha
        assert "supabase fora do ar" in estado.fontes_com_falha["busca_vetorial"]
        assert "RuntimeError" in estado.fontes_com_falha["busca_vetorial"]


class TestFalhaQueNaoLevanta:
    """
    A SupabaseVectorTool devolve a falha embutida numa string em vez de
    levantar — é o modo de falha mais comum (chave de embedding sem crédito,
    Supabase fora, RPC ausente). Como não passa por nenhum `except`, era o
    caminho que degradava sem deixar rastro nenhum.
    """

    def test_erro_devolvido_como_texto_fica_registrado(self, estado, monkeypatch):
        modulo = _modulo()

        class _FerramentaComErro:
            # A etapa loga `.client` e `.embedding_function` antes de buscar.
            client = object()
            embedding_function = object()

            def _run_with_raw(self, **_kwargs):
                msg = (
                    "Erro na busca vetorial Supabase para 'x': Error code: 429 - "
                    "{'error': {'code': 'credit_balance_exhausted'}}"
                )
                return msg, []

        import importlib

        # De novo pelo módulo, e não pela string pontilhada: `tools/__init__.py`
        # reexporta e sombreia o nome do submódulo.
        modulo_ferramenta = importlib.import_module(
            "subjective_question_generation.tools.supabase_vector_tool"
        )

        monkeypatch.setattr(modulo, "_construir_query_otimizada", lambda *_a, **_k: ["consulta"])
        monkeypatch.setattr(modulo_ferramenta, "SupabaseVectorTool", _FerramentaComErro)

        realizar_pesquisa(estado, log_results=False)

        registrados = [v for k, v in estado.fontes_com_falha.items() if k.startswith("busca_vetorial")]
        assert registrados, f"a falha não foi registrada: {estado.fontes_com_falha}"
        assert any("429" in v for v in registrados)

    def test_falha_total_nao_produz_referencias_fantasma(self, estado, monkeypatch):
        """Zero referências é o resultado honesto — não uma lista com a mensagem de erro."""
        import importlib

        modulo = _modulo()
        modulo_ferramenta = importlib.import_module(
            "subjective_question_generation.tools.supabase_vector_tool"
        )

        class _FerramentaComErro:
            client = object()
            embedding_function = object()

            def _run_with_raw(self, **_kwargs):
                return "Erro na busca vetorial Supabase para 'x': timeout", []

        monkeypatch.setattr(modulo, "_construir_query_otimizada", lambda *_a, **_k: ["c1", "c2"])
        monkeypatch.setattr(modulo_ferramenta, "SupabaseVectorTool", _FerramentaComErro)

        realizar_pesquisa(estado, log_results=False)

        assert estado.referencias_rag == []
        assert "Base de Conhecimento Supabase" not in (estado.fontes_pesquisa or [])


class TestContextoDeFallback:
    def test_contexto_nunca_fica_vazio(self, estado, monkeypatch):
        """
        String vazia é lida pelo modelo como licença para completar de
        memória — a lição 1 do doc de transferência. O retorno tem que ser uma
        instrução.
        """
        _quebrar_busca_vetorial(monkeypatch, RuntimeError("falhou"))

        realizar_pesquisa(estado, log_results=False)

        assert estado.contexto_pesquisa
        assert estado.contexto_pesquisa.strip() != ""

    def test_contexto_proibe_invencao_explicitamente(self, estado, monkeypatch):
        _quebrar_busca_vetorial(monkeypatch, RuntimeError("falhou"))

        realizar_pesquisa(estado, log_results=False)

        texto = estado.contexto_pesquisa.lower()
        assert "não cite" in texto
        assert "não invente" in texto

    def test_referencias_rag_ficam_vazias_e_nao_none(self, estado, monkeypatch):
        """`formatar_questao` faz `or []`, mas o harness conta o comprimento."""
        _quebrar_busca_vetorial(monkeypatch, RuntimeError("falhou"))

        realizar_pesquisa(estado, log_results=False)

        assert estado.referencias_rag == []


class TestPlumbingDeEstado:
    def test_campo_esta_declarado_no_flowstate(self):
        """
        O LangGraph descarta em silêncio chave devolvida que não seja campo
        declarado. Sem isto, `fontes_com_falha` evaporaria entre os nós.
        """
        assert "fontes_com_falha" in FlowState.model_fields

    def test_campo_esta_na_saida_declarada_da_etapa(self):
        """Todo wrapper lê get_step_requirements()[etapa]; a saída documenta o contrato."""
        from subjective_question_generation.utils.state_helpers import get_step_requirements

        assert "fontes_com_falha" in get_step_requirements()["realizar_pesquisa"]["saida"]

    def test_campo_sobrevive_ao_round_trip_do_create_state_update(self, estado):
        """
        Cada nó serializa o estado inteiro com model_dump() e o LangGraph o
        revalida com FlowState(**d). Um campo que não sobrevive a esse ciclo
        some sem erro.
        """
        from subjective_question_generation.utils.state_helpers import create_state_update

        estado.fontes_com_falha["pesquisa_contextual"] = "RuntimeError: falhou"

        d = create_state_update(estado, {"fontes_com_falha": estado.fontes_com_falha}, "realizar_pesquisa")
        reconstruido = FlowState(**d)

        assert reconstruido.fontes_com_falha == {"pesquisa_contextual": "RuntimeError: falhou"}
