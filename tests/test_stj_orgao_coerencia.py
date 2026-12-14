"""
STJ Dados Abertos — órgão pela disciplina, palavra inteira e coerência de classe.

Caso real que motivou estes testes: uma apelação de Direito Civil saiu criminal
porque a única jurisprudência que chegou foi AÇÃO PENAL 985 e 953, da Corte
Especial. Três causas, cada uma travada aqui:

1. o orquestrador consultava sempre a Corte Especial, cujo dump é dominado por
   ação penal originária;
2. o filtro local contava termo por substring no inteiro teor ("danos" dentro
   de qualquer acórdão penal longo);
3. nada descartava acórdão de classe criminal pedido para disciplina cível.
"""

from __future__ import annotations

import httpx
import pytest

from subjective_question_generation.research.sources.stj_open_data import (
    DATASETS_ESPELHOS,
    ORGAO_PADRAO,
    ORGAOS_POR_DISCIPLINA,
    STJOpenDataClient,
    classe_penal,
    orgaos_stj_para_disciplina,
)
from subjective_question_generation.tools.exceptions import SourceEmptyError
from subjective_question_generation.utils.constants import MATERIAS

pytestmark = pytest.mark.unit

CKAN = "https://dadosabertos.web.stj.jus.br/api/3/action"
URL_DUMP = "https://dadosabertos.web.stj.jus.br/dataset/arquivo/20261130.json"


def _espelho(ementa: str, classe: str = "RECURSO ESPECIAL", sigla: str = "REsp", numero="1"):
    return {
        "id": numero,
        "numeroProcesso": numero,
        "numeroRegistro": f"2026{numero}",
        "ementa": ementa,
        "decisao": "Por unanimidade, negou provimento.",
        "descricaoClasse": classe,
        "siglaClasse": sigla,
        "dataDecisao": "20261110",
    }


@pytest.fixture
def dump(respx_mock):
    """Intercepta CKAN e o dump; devolve uma função que define os espelhos."""
    respx_mock.get(url__startswith=f"{CKAN}/package_show").mock(
        return_value=httpx.Response(
            200,
            json={
                "result": {
                    "resources": [{"name": "20261130.json", "format": "JSON", "url": URL_DUMP}]
                }
            },
        )
    )

    def definir(espelhos):
        respx_mock.get(URL_DUMP).mock(return_value=httpx.Response(200, json=espelhos))

    return definir


class TestOrgaoPorDisciplina:
    def test_civil_nao_usa_corte_especial(self):
        orgaos = orgaos_stj_para_disciplina("Direito Civil")
        assert ORGAO_PADRAO not in orgaos
        assert set(orgaos) == {"TERCEIRA TURMA", "QUARTA TURMA"}

    def test_penal_vai_para_as_turmas_criminais(self):
        assert set(orgaos_stj_para_disciplina("Direito Processual Penal")) == {
            "QUINTA TURMA",
            "SEXTA TURMA",
        }

    def test_publico_vai_para_primeira_e_segunda_turmas(self):
        assert set(orgaos_stj_para_disciplina("Direito Tributário")) == {
            "PRIMEIRA TURMA",
            "SEGUNDA TURMA",
        }

    def test_nao_mapeada_mantem_corte_especial(self):
        assert orgaos_stj_para_disciplina("Direito do Trabalho") == (ORGAO_PADRAO,)
        assert orgaos_stj_para_disciplina("Direito Eleitoral") == (ORGAO_PADRAO,)
        assert orgaos_stj_para_disciplina(None) == (ORGAO_PADRAO,)

    def test_mapa_usa_nomes_reais_de_disciplina_e_de_orgao(self):
        """Um nome digitado errado cairia em silêncio na Corte Especial."""
        assert set(ORGAOS_POR_DISCIPLINA) <= set(MATERIAS)
        for orgaos in ORGAOS_POR_DISCIPLINA.values():
            assert set(orgaos) <= set(DATASETS_ESPELHOS)


class TestPalavraInteira:
    async def test_singular_nao_casa_plural(self, dump):
        """'dano' não casa 'danos': palavra inteira, sem radical."""
        dump([_espelho("RESPONSABILIDADE CIVIL. DANOS MATERIAIS. INDENIZAÇÃO.")])
        async with STJOpenDataClient() as c:
            with pytest.raises(SourceEmptyError):
                await c.buscar_acordaos("dano", orgao="TERCEIRA TURMA", arquivo="20261130")

    async def test_termo_colado_em_outra_palavra_nao_conta(self, dump):
        dump([_espelho("ADMINISTRATIVO. EXAMEDO PSICOLÓGICO. INDENIZACAOX.")])
        async with STJOpenDataClient() as c:
            with pytest.raises(SourceEmptyError):
                await c.buscar_acordaos(
                    "exame indenizacao", orgao="TERCEIRA TURMA", arquivo="20261130"
                )

    async def test_palavra_inteira_continua_casando_sem_acento(self, dump):
        dump([_espelho("CONCURSO PÚBLICO. EXAME PSICOTÉCNICO. REPROVAÇÃO INDEVIDA.")])
        async with STJOpenDataClient() as c:
            itens = await c.buscar_acordaos(
                "exame psicotecnico reprovacao", orgao="TERCEIRA TURMA", arquivo="20261130"
            )
        assert len(itens) == 1


class TestCoerenciaDeClasse:
    EMENTA = "AÇÃO PENAL. INDENIZAÇÃO POR DANOS MORAIS. EXAME PERICIAL. CONDENAÇÃO INDEVIDA."

    def test_classes_criminais_reconhecidas(self):
        assert classe_penal({"descricaoClasse": "AÇÃO PENAL", "siglaClasse": "APn"})
        assert classe_penal({"descricaoClasse": "AGRAVO REGIMENTAL NO INQUÉRITO"})
        assert classe_penal({"descricaoClasse": "REVISÃO CRIMINAL", "siglaClasse": "RvCr"})
        assert not classe_penal({"descricaoClasse": "RECURSO ESPECIAL", "siglaClasse": "REsp"})
        # HC nas Turmas cíveis é prisão civil por alimentos: não é descartado.
        assert not classe_penal({"descricaoClasse": "AGRAVO INTERNO NO HABEAS CORPUS"})

    async def test_acao_penal_descartada_para_direito_civil(self, dump):
        dump(
            [
                _espelho(self.EMENTA, "AÇÃO PENAL", "APn", "985"),
                _espelho("CIVIL. INDENIZAÇÃO POR DANOS MORAIS. EXAME.", numero="2"),
            ]
        )
        async with STJOpenDataClient() as c:
            itens = await c.buscar_acordaos(
                "indenização danos morais exame",
                orgao="CORTE ESPECIAL",
                arquivo="20261130",
                discipline="Direito Civil",
            )
        assert [i.process_number for i in itens] == ["2"]

    async def test_so_acao_penal_vira_fonte_vazia_com_motivo(self, dump):
        dump([_espelho(self.EMENTA, "AÇÃO PENAL", "APn", "985")])
        async with STJOpenDataClient() as c:
            with pytest.raises(SourceEmptyError) as exc:
                await c.buscar_acordaos(
                    "indenização danos morais exame",
                    orgao="CORTE ESPECIAL",
                    arquivo="20261130",
                    discipline="Direito Civil",
                )
        assert "descartado" in exc.value.detail

    async def test_acao_penal_mantida_para_direito_penal(self, dump):
        dump([_espelho(self.EMENTA, "AÇÃO PENAL", "APn", "985")])
        async with STJOpenDataClient() as c:
            itens = await c.buscar_acordaos(
                "indenização danos morais exame",
                orgao="CORTE ESPECIAL",
                arquivo="20261130",
                discipline="Direito Penal",
            )
        assert len(itens) == 1


class _STJFalso:
    """Registra o órgão pedido; nenhum acesso à rede."""

    chamadas_rede = 0

    def __init__(self) -> None:
        self.orgaos: list = []

    async def buscar_acordaos(self, consulta, *, orgao=None, **_k):
        self.orgaos.append(orgao)
        raise SourceEmptyError("STJ Dados Abertos", consulta)

    async def fechar(self) -> None:
        return None


class _Vazia:
    configurado = False
    tribunais = ()
    chamadas_rede = 0

    async def buscar_normas(self, consulta, **_k):
        raise SourceEmptyError("fonte", consulta)

    async def fechar(self) -> None:
        return None


def _orquestrador(stj):
    from subjective_question_generation.research.orchestrator import ResearchOrchestrator

    return ResearchOrchestrator(
        stj=stj,
        datajud=_Vazia(),
        senado=_Vazia(),
        jurisprudencias=_Vazia(),
        planalto=_Vazia(),
        exordial=_Vazia(),
    )


class TestOrquestradorResolveOrgao:
    async def test_civil_consulta_turmas_de_direito_privado(self):
        stj = _STJFalso()
        rel = await _orquestrador(stj).pesquisar("danos morais", discipline="Direito Civil")
        assert stj.orgaos == [("TERCEIRA TURMA", "QUARTA TURMA")]
        assert "STJ Dados Abertos" in rel.fontes_vazias

    async def test_nao_mapeada_consulta_corte_especial(self):
        stj = _STJFalso()
        await _orquestrador(stj).pesquisar("verbas rescisorias", discipline="Direito do Trabalho")
        assert stj.orgaos == [("CORTE ESPECIAL",)]

    async def test_orgao_explicito_prevalece(self):
        stj = _STJFalso()
        await _orquestrador(stj).pesquisar(
            "danos morais", discipline="Direito Civil", orgao_stj="SEGUNDA SECAO"
        )
        assert stj.orgaos == [("SEGUNDA SECAO",)]
