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
    def test_registra_as_normas_citadas(self):
        s = estado()
        verificar_legislacao_citada(s, log_results=False)

        normas = {(d["sigla"], d["numero"]) for d in s.legislacao_consultada}
        assert ("LEI", 8112) in normas
        assert ("CON", None) in normas

    def test_situacao_nasce_nao_apurada(self):
        """
        `None` é "não apurado"; `False` seria "apurado e está vigente".
        Confundi-los faria o relatório afirmar vigência que ninguém conferiu.
        """
        s = estado()
        verificar_legislacao_citada(s, log_results=False)

        assert all(d["situacao"] is None for d in s.legislacao_consultada)
        assert all(d["revogado"] is None for d in s.legislacao_consultada)

    def test_nao_ha_dispositivo_revogado_sem_apuracao(self):
        s = estado()
        verificar_legislacao_citada(s, log_results=False)
        assert s.dispositivos_revogados == []

    def test_varre_enunciado_perguntas_e_resposta(self):
        """A citação inventada aparece em qualquer um dos três."""
        s = estado(
            texto_apoio="Caso regido pela Lei 9.784/1999.",
            perguntas=["Considere o Decreto-Lei 4.657/1942."],
            padrao_resposta="Aplica-se a Lei 8.429/1992.",
        )
        verificar_legislacao_citada(s, log_results=False)

        numeros = {d["numero"] for d in s.legislacao_consultada}
        assert {9784, 4657, 8429} <= numeros

    def test_texto_vazio_nao_explode(self):
        s = estado(texto_apoio="", perguntas=[], padrao_resposta="")
        verificar_legislacao_citada(s, log_results=False)
        assert s.legislacao_consultada == []

    def test_falha_vira_registro_e_nao_excecao(self, monkeypatch):
        """Observação não pode custar uma geração já paga."""
        import importlib

        modulo = importlib.import_module(
            "subjective_question_generation.flow.etapas.verificar_legislacao"
        )

        def explode(*_a, **_k):
            raise RuntimeError("regex quebrou")

        monkeypatch.setattr(modulo, "extrair_citacoes_de_norma", explode)

        s = estado()
        verificar_legislacao_citada(s, log_results=False)  # não deve levantar

        assert "verificacao_legislacao" in s.fontes_com_falha
        assert "regex quebrou" in s.fontes_com_falha["verificacao_legislacao"]


class TestInterruptorDeRollback:
    def test_desligado_vira_passthrough(self, monkeypatch):
        """
        Sem este interruptor a injeção da âncora nos prompts seria
        inentregável em produção: não haveria como desligar sem redeploy.
        """
        monkeypatch.setenv("USE_EVIDENCE_PIPELINE", "false")

        s = estado()
        verificar_legislacao_citada(s, log_results=False)

        assert s.legislacao_consultada == []

    @pytest.mark.parametrize("valor", ["true", "TRUE", "1", "", "qualquer-coisa"])
    def test_qualquer_valor_diferente_de_false_mantem_ligado(self, monkeypatch, valor):
        monkeypatch.setenv("USE_EVIDENCE_PIPELINE", valor)

        s = estado()
        verificar_legislacao_citada(s, log_results=False)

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

    def test_sobrevive_ao_round_trip_do_estado(self):
        from subjective_question_generation.utils.state_helpers import create_state_update

        s = estado()
        verificar_legislacao_citada(s, log_results=False)
        antes = s.legislacao_consultada

        d = create_state_update(s, {"legislacao_consultada": antes}, "verificar_legislacao_citada")
        assert FlowState(**d).legislacao_consultada == antes
