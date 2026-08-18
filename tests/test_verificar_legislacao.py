"""
Verificação determinística das normas citadas no texto gerado.

A regra é "sempre que uma lei for citada, conferir". No serviço oral isso era
uma ferramenta que o agente decidia chamar — e, em execução real, ele chamou
numa geração e não chamou na seguinte. O requisito é sobre **o texto
produzido**, não sobre a disposição do modelo, e é isso que estes testes
travam.

Nesta fase o nó só observa: não altera prompt, não bloqueia, não regenera.
"""

from __future__ import annotations

import pytest

from subjective_question_generation.flow.etapas.verificar_legislacao import (
    verificar_legislacao_citada,
)
from subjective_question_generation.models.schemas import FlowState, TipoQuestao
from subjective_question_generation.research.sources.senado_legis import (
    extrair_citacoes_de_norma,
)

pytestmark = pytest.mark.unit

SENADO = "https://legis.senado.leg.br/dadosabertos/legislacao"
PLANALTO = "https://www.planalto.gov.br/ccivil_03"


@pytest.fixture
def fontes_mockadas(respx_mock):
    """
    Intercepta Senado e Planalto.

    Sem isto, cada teste do nó bate nas duas APIs de verdade — lento, instável
    e dependente de rede. `respx` substitui o transporte do httpx, então
    exercita o cliente inteiro (retry, circuit breaker, parsing) sem sair da
    máquina.
    """
    import httpx

    from .conftest_fontes import HTML_PLANALTO, payload_senado_sem_alteracoes

    respx_mock.get(url__startswith=SENADO).mock(
        return_value=httpx.Response(200, json=payload_senado_sem_alteracoes())
    )
    respx_mock.get(url__startswith=PLANALTO).mock(
        return_value=httpx.Response(200, content=HTML_PLANALTO)
    )
    return respx_mock


def estado(**over) -> FlowState:
    dados = {
        "disciplina": "Direito Administrativo",
        "tipo_questao": TipoQuestao.PADRAO,
        "texto_apoio": "O servidor foi exonerado sem processo administrativo.",
        "perguntas": ["Analise a validade do ato."],
        "padrao_resposta": (
            "O art. 37 da Lei 8.112/1990 exige processo. A Constituição Federal, "
            "Art. 5º, LV, garante o contraditório."
        ),
    }
    dados.update(over)
    return FlowState(**dados)


class TestExtracaoDeNormas:
    def test_reconhece_as_grafias_do_acervo(self):
        """As formas medidas em produção no serviço oral."""
        texto = (
            "Lei nº 8.112/1990 · Lei 8112 de 1990 · LC 95/98 · "
            "Decreto-Lei 2.848/1940 · MP 1.045/2021 · EC 45/2004"
        )
        siglas = {c.sigla for c in extrair_citacoes_de_norma(texto)}
        assert {"LEI", "LCP", "DEL", "MPV", "EMC"} <= siglas

    def test_ano_de_dois_digitos_resolve_com_corte_em_40(self):
        assert extrair_citacoes_de_norma("LC 95/98")[0].ano == 1998
        assert extrair_citacoes_de_norma("Lei 14.133/21")[0].ano == 2021

    @pytest.mark.parametrize(
        ("citacao", "ano"),
        [
            ("Decreto 20.910/32", 1932),   # prescrição contra a Fazenda Pública
            ("Decreto-Lei 4.657/42", 1942),  # LINDB
            ("Lei 5.172/66", 1966),          # CTN
        ],
    )
    def test_norma_anterior_a_1940_nao_vira_do_seculo_XXI(self, citacao, ano):
        """
        O corte em 40 sozinho mandava `Decreto 20.910/32` para 2032. A norma
        "de 2032" não existe na base do Senado, e a consulta a classificava
        como INEXISTENTE — instruindo o modelo a não citar um decreto real e
        clássico. Falso positivo desses é o que ensina a desligar a verificação.
        """
        assert extrair_citacoes_de_norma(citacao)[0].ano == ano

    def test_nenhuma_citacao_resolve_para_o_futuro(self):
        from datetime import datetime

        atual = datetime.now().year
        for dois_digitos in range(0, 100):
            c = extrair_citacoes_de_norma(f"Lei 1.234/{dois_digitos:02d}")[0]
            assert c.ano <= atual, f"/{dois_digitos:02d} resolveu para {c.ano}"

    def test_artigo_antes_da_norma(self):
        c = extrair_citacoes_de_norma("art. 37 da Lei 8.112/1990")[0]
        assert (c.numero, c.artigo) == (8112, "37")

    def test_artigo_depois_so_conta_se_estiver_grudado(self):
        """
        Sem essa exigência, "A Lei 14.133/2021 mudou tudo. Já o art. 5º trata..."
        colaria o art. 5º na Lei 14.133 e a verificação rodaria contra a norma
        errada.
        """
        colado = extrair_citacoes_de_norma("Constituição Federal, Art. 65")
        assert colado[0].artigo == "65"

        separado = extrair_citacoes_de_norma(
            "A Lei 14.133/2021 mudou tudo. Depois disso, muita coisa aconteceu no país."
        )
        assert separado[0].artigo is None

    def test_constituicao_usa_finditer_e_nao_search(self):
        """
        Ela é quase sempre mencionada mais de uma vez, e ficar só com a
        primeira ocorrência perdia o artigo quando a menção de abertura era
        genérica.
        """
        texto = (
            "Trata-se de matéria constitucional. A Constituição Federal é clara. "
            "Nos termos da Constituição Federal, Art. 37, a administração obedece "
            "à legalidade."
        )
        cf = [c for c in extrair_citacoes_de_norma(texto) if c.sigla == "CON"]
        assert cf and any(c.artigo == "37" for c in cf)

    def test_poda_de_mencao_sem_artigo(self):
        """
        Um texto cita a norma de passagem antes de invocar o dispositivo. Sem a
        poda, a ficha sem artigo entra junto, a apuração roda sem alvo e deixa
        passar dispositivo revogado — que é o que a verificação existe para
        impedir.
        """
        texto = "Aplica-se a Lei 8.112/1990. Especificamente, o art. 37 da Lei 8.112/1990."
        fichas = [c for c in extrair_citacoes_de_norma(texto) if c.numero == 8112]
        assert len(fichas) == 1
        assert fichas[0].artigo == "37"

    def test_respeita_o_limite(self):
        texto = " ".join(f"Lei {n}.000/2020" for n in range(1, 30))
        assert len(extrair_citacoes_de_norma(texto, limite=5)) == 5


class TestNoEmModoObservacao:
    async def test_registra_as_normas_citadas(self, fontes_mockadas):
        s = estado()
        await verificar_legislacao_citada(s, log_results=False)

        normas = {(d["sigla"], d["numero"]) for d in s.legislacao_consultada}
        assert ("LEI", 8112) in normas
        assert ("CON", None) in normas

    async def test_vigencia_e_apurada_quando_a_fonte_responde(self, fontes_mockadas):
        """
        `None` significa "não apurado" e `False`, "apurado e está vigente".
        Confundi-los faria o relatório afirmar vigência que ninguém conferiu —
        e é o que este teste garante que não acontece quando o Senado responde.
        """
        s = estado()
        await verificar_legislacao_citada(s, log_results=False)

        apuradas = [d for d in s.legislacao_consultada if d.get("artigo")]
        assert apuradas, "nenhuma norma com artigo foi apurada"
        assert all(d["revogado"] is False for d in apuradas)
        assert all(d["situacao"] for d in apuradas)

    async def test_vigencia_fica_nao_apurada_quando_a_fonte_falha(self, respx_mock):
        """A distinção precisa sobreviver à indisponibilidade."""
        import httpx

        respx_mock.get(url__startswith=SENADO).mock(return_value=httpx.Response(503))
        respx_mock.get(url__startswith=PLANALTO).mock(return_value=httpx.Response(503))

        s = estado()
        await verificar_legislacao_citada(s, log_results=False)

        assert all(d["situacao"] is None for d in s.legislacao_consultada)
        assert all(d["revogado"] is None for d in s.legislacao_consultada)

    async def test_dispositivo_revogado_e_sinalizado(self, respx_mock):
        """O número que justifica o resto do projeto."""
        import httpx

        from .conftest_fontes import HTML_PLANALTO, payload_senado_artigo_revogado

        respx_mock.get(url__startswith=SENADO).mock(
            return_value=httpx.Response(200, json=payload_senado_artigo_revogado())
        )
        respx_mock.get(url__startswith=PLANALTO).mock(
            return_value=httpx.Response(200, content=HTML_PLANALTO)
        )

        s = estado()
        await verificar_legislacao_citada(s, log_results=False)

        assert s.dispositivos_revogados, "revogação não foi sinalizada"

    async def test_contexto_de_legislacao_e_renderizado(self, fontes_mockadas):
        """
        Vai para o estado pronto para o prompt, e não recalculado por etapa:
        todos os nós que o consumirem precisam ver o MESMO material.
        """
        s = estado()
        await verificar_legislacao_citada(s, log_results=False)

        assert "LEGISLAÇÃO —" in s.contexto_legislacao
        assert "TEXTO CONSOLIDADO (Planalto)" in s.contexto_legislacao

    async def test_varre_enunciado_perguntas_e_resposta(self, fontes_mockadas):
        """A citação inventada aparece em qualquer um dos três."""
        s = estado(
            texto_apoio="Caso regido pela Lei 9.784/1999.",
            perguntas=["Considere o Decreto-Lei 4.657/1942."],
            padrao_resposta="Aplica-se a Lei 8.429/1992.",
        )
        await verificar_legislacao_citada(s, log_results=False)

        numeros = {d["numero"] for d in s.legislacao_consultada}
        assert {9784, 4657, 8429} <= numeros

    async def test_texto_vazio_nao_explode(self, fontes_mockadas):
        s = estado(texto_apoio="", perguntas=[], padrao_resposta="")
        await verificar_legislacao_citada(s, log_results=False)
        assert s.legislacao_consultada == []

    async def test_falha_vira_registro_e_nao_excecao(self, monkeypatch, fontes_mockadas):
        """Observação não pode custar uma geração já paga."""
        import importlib

        modulo = importlib.import_module(
            "subjective_question_generation.flow.etapas.verificar_legislacao"
        )

        def explode(*_a, **_k):
            raise RuntimeError("regex quebrou")

        monkeypatch.setattr(modulo, "extrair_citacoes_de_norma", explode)

        s = estado()
        await verificar_legislacao_citada(s, log_results=False)  # não deve levantar

        assert "verificacao_legislacao" in s.fontes_com_falha
        assert "regex quebrou" in s.fontes_com_falha["verificacao_legislacao"]


class TestInterruptorDeRollback:
    async def test_desligado_vira_passthrough(self, monkeypatch):
        """
        Sem este interruptor a injeção da âncora nos prompts seria
        inentregável em produção: não haveria como desligar sem redeploy.
        """
        monkeypatch.setenv("USE_EVIDENCE_PIPELINE", "false")

        s = estado()
        await verificar_legislacao_citada(s, log_results=False)

        assert s.legislacao_consultada == []

    @pytest.mark.parametrize("valor", ["true", "TRUE", "1", "", "qualquer-coisa"])
    async def test_qualquer_valor_diferente_de_false_mantem_ligado(self, monkeypatch, valor, fontes_mockadas):
        monkeypatch.setenv("USE_EVIDENCE_PIPELINE", valor)

        s = estado()
        await verificar_legislacao_citada(s, log_results=False)

        assert s.legislacao_consultada


class TestPlumbingDoGrafo:
    def test_no_esta_registrado_nos_requisitos(self):
        """Wrapper sem entrada em get_step_requirements levanta KeyError."""
        from subjective_question_generation.utils.state_helpers import get_step_requirements

        assert "verificar_legislacao_citada" in get_step_requirements()

    def test_campo_esta_declarado_no_flowstate(self):
        """Chave não declarada é descartada em silêncio pelo LangGraph."""
        assert "legislacao_consultada" in FlowState.model_fields

    def test_no_esta_entre_resposta_e_quesitos(self):
        from subjective_question_generation.flow.questao_flow import get_questao_graph

        arestas = {(e.source, e.target) for e in get_questao_graph().get_graph().edges}
        assert ("gerar_resposta", "verificar_legislacao_citada") in arestas
        assert ("verificar_legislacao_citada", "gerar_quesitos") in arestas

    async def test_sobrevive_ao_round_trip_do_estado(self, fontes_mockadas):
        from subjective_question_generation.utils.state_helpers import create_state_update

        s = estado()
        await verificar_legislacao_citada(s, log_results=False)
        antes = s.legislacao_consultada

        d = create_state_update(s, {"legislacao_consultada": antes}, "verificar_legislacao_citada")
        assert FlowState(**d).legislacao_consultada == antes
