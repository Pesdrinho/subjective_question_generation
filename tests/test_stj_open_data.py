"""
STJ Dados Abertos — a fonte de inteiro teor oficial.

Não é uma API de consulta: o portal publica **dumps mensais**, um dataset por
órgão julgador, e a busca é local sobre o arquivo baixado. Isso tem duas
consequências que estes testes travam:

1. **a comparação precisa ignorar acento**, porque o acervo é redigido em caixa
   alta acentuada ("PRESCRIÇÃO", "CONTRATO BANCÁRIO") e a consulta raramente é;
2. **a correspondência exige cobertura**, não uma palavra solta: um termo comum
   casaria com quase todo acórdão e produziria resultado para qualquer consulta.

Medido contra o acervo real em 18/08/2026: mediana de **348 palavras** por
acórdão (contra ~85 dos chunks do corpus próprio) e 0 de 84 acórdãos sem texto
aproveitável. É por isso que esta fonte é `official_primary` e vence a disputa
por âncora.
"""

from __future__ import annotations

import httpx
import pytest

from subjective_question_generation.research.sources.stj_open_data import (
    STJOpenDataClient,
    _sem_acento,
    espelho_para_evidencia,
)
from subjective_question_generation.tools.exceptions import SourceEmptyError

pytestmark = pytest.mark.unit

CKAN = "https://dadosabertos.web.stj.jus.br/api/3/action"
URL_DUMP = "https://dadosabertos.web.stj.jus.br/dataset/arquivo/20260630.json"


def _espelho(ementa: str, numero: str = "202400123456") -> dict:
    return {
        "id": numero,
        "numeroDocumento": numero,
        "ementa": ementa,
        "decisao": "A Turma, por unanimidade, negou provimento ao recurso.",
        "ministroRelator": "Ministro Fulano de Tal",
        "nomeOrgaoJulgador": "PRIMEIRA SEÇÃO",
        "descricaoClasse": "RECURSO ESPECIAL",
        "dataDecisao": "20260610",
        "dataPublicacao": "20260630",
    }


@pytest.fixture
def ckan(respx_mock):
    """Intercepta a listagem CKAN e o download do dump."""
    respx_mock.get(url__startswith=f"{CKAN}/package_show").mock(
        return_value=httpx.Response(
            200,
            json={
                "result": {
                    "resources": [
                        {"name": "20260630.json", "format": "JSON", "url": URL_DUMP},
                        {"name": "20260531.json", "format": "JSON", "url": URL_DUMP},
                        {"name": "leiame.txt", "format": "TXT", "url": URL_DUMP},
                    ]
                }
            },
        )
    )
    return respx_mock


def _dump(respx_mock, espelhos):
    respx_mock.get(URL_DUMP).mock(return_value=httpx.Response(200, json=espelhos))


class TestNormalizacaoDeAcento:
    """
    A busca fazia apenas `lower()`. Medido no acervo real:
    "prescricao tributaria credito" achava 0 de 6 meses; com normalização, 4.
    """

    def test_remove_acento_e_caixa(self):
        assert _sem_acento("PRESCRIÇÃO TRIBUTÁRIA") == "prescricao tributaria"
        assert _sem_acento("Contrato Bancário") == "contrato bancario"

    async def test_consulta_sem_acento_acha_acervo_acentuado(self, ckan):
        _dump(
            ckan,
            [
                _espelho(
                    "PROCESSUAL CIVIL E TRIBUTÁRIO. PRESCRIÇÃO DO CRÉDITO TRIBUTÁRIO. "
                    "EXECUÇÃO FISCAL. TERMO INICIAL."
                )
            ],
        )

        async with STJOpenDataClient() as c:
            itens = await c.buscar_acordaos(
                "prescricao tributaria credito", orgao="PRIMEIRA SECAO", arquivo="20260630"
            )

        assert len(itens) == 1

    async def test_consulta_acentuada_acha_o_mesmo(self, ckan):
        """A normalização vale dos dois lados — a consulta pode vir acentuada."""
        _dump(ckan, [_espelho("PRESCRIÇÃO DO CRÉDITO TRIBUTÁRIO EM EXECUÇÃO FISCAL.")])

        async with STJOpenDataClient() as c:
            itens = await c.buscar_acordaos(
                "prescrição tributária crédito", orgao="PRIMEIRA SECAO", arquivo="20260630"
            )

        assert len(itens) == 1


class TestCoberturaDaConsulta:
    async def test_palavra_solta_nao_basta(self, ckan):
        """
        Um termo comum casaria com quase todo acórdão e produziria resultado
        para qualquer consulta — inclusive uma sem relação com o acervo.
        """
        _dump(ckan, [_espelho("ADMINISTRATIVO. SERVIDOR PÚBLICO. GRATIFICAÇÃO.")])

        async with STJOpenDataClient() as c:
            with pytest.raises(SourceEmptyError):
                await c.buscar_acordaos(
                    "improbidade administrativa dolo especifico",
                    orgao="PRIMEIRA SECAO",
                    arquivo="20260630",
                )

    async def test_ausencia_e_fato_apurado_e_nao_falha(self, ckan):
        """
        `SourceEmptyError` é diferente de `SourceUnavailableError`: a fonte
        respondeu e não há acórdão com esses termos. Tratar os dois como "erro"
        faz o relatório mentir sobre a saúde do sistema.
        """
        _dump(ckan, [_espelho("PENAL. TRÁFICO DE DROGAS. DOSIMETRIA.")])

        async with STJOpenDataClient() as c:
            with pytest.raises(SourceEmptyError):
                await c.buscar_acordaos(
                    "improbidade administrativa dolo",
                    orgao="PRIMEIRA SECAO",
                    arquivo="20260630",
                )


class TestContratoDeEvidencia:
    def test_acordao_do_stj_e_fonte_primaria_verificada(self):
        """
        É o que faz o STJ vencer a disputa por âncora contra a
        jurisprudencias.ai, que entrega recorte e nunca passa de
        `identity_verified`.
        """
        item = espelho_para_evidencia(
            _espelho("ADMINISTRATIVO. IMPROBIDADE. " + "texto do acórdão " * 60),
            "Direito Administrativo",
        )

        assert item.source_type == "judgment"
        assert item.authority_level == "official_primary"
        assert item.official_url, "fonte primária exige URL oficial"
        assert item.palavras > 100

    def test_orgao_desconhecido_falha_alto(self):
        """Erro de programação, não de fonte: melhor explodir do que buscar em silêncio no lugar errado."""
        import asyncio

        async def _chamar():
            async with STJOpenDataClient() as c:
                await c.buscar_acordaos("qualquer coisa", orgao="QUINTA CAMARA")

        with pytest.raises(ValueError, match="órgão julgador desconhecido"):
            asyncio.run(_chamar())
