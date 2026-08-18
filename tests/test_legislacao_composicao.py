"""
Composição Senado + Planalto.

O que se exige da composição:

- **a falha de uma não anula a outra** — saber que o artigo está revogado já é
  resposta útil sem o texto, e o texto sem a vigência também;
- **se as duas falharem, o retorno é instrução, não ficha vazia** — devolver
  card com "✓" convidaria o modelo a citar uma lei que não existe;
- **revogação total ≠ revogação parcial** — o art. 8º da Lei 8.112/1990 tem o
  inciso III revogado e o caput em pleno vigor, e reprovar toda questão que
  cite o artigo é pior que não ter gate.

Tudo com `respx`: exercita o cliente inteiro — retry, circuit breaker,
parsing — sem sair da máquina.
"""

from __future__ import annotations

import httpx
import pytest

from subjective_question_generation.research.legislacao import (
    consultar_legislacao,
    formatar_norma,
)
from subjective_question_generation.research.sources.planalto import PlanaltoClient
from subjective_question_generation.research.sources.senado_legis import SenadoLegisClient

from .conftest_fontes import (
    HTML_PLANALTO,
    payload_senado_artigo_revogado,
    payload_senado_revogacao_parcial,
    payload_senado_sem_alteracoes,
)

pytestmark = pytest.mark.unit

SENADO = "https://legis.senado.leg.br/dadosabertos/legislacao"
PLANALTO = "https://www.planalto.gov.br/ccivil_03"


async def _consultar(referencia="Lei 8.112/1990", artigo="37"):
    async with SenadoLegisClient() as senado, PlanaltoClient() as planalto:
        return await consultar_legislacao(senado, planalto, referencia, artigo)


class TestVigencia:
    async def test_artigo_revogado_e_detectado(self, respx_mock):
        respx_mock.get(url__startswith=SENADO).mock(
            return_value=httpx.Response(200, json=payload_senado_artigo_revogado())
        )
        respx_mock.get(url__startswith=PLANALTO).mock(
            return_value=httpx.Response(200, content=HTML_PLANALTO)
        )

        dados = await _consultar()

        assert dados["revogado"] is True
        assert "REVOGADO" in dados["situacao"].upper()

    async def test_revogacao_de_inciso_nao_revoga_o_caput(self, respx_mock):
        """
        Art. 8º da Lei 8.112: inciso III revogado, caput em pleno vigor.
        Tratar os dois como um só faria o gate reprovar questão sem defeito.
        """
        respx_mock.get(url__startswith=SENADO).mock(
            return_value=httpx.Response(200, json=payload_senado_revogacao_parcial())
        )
        respx_mock.get(url__startswith=PLANALTO).mock(
            return_value=httpx.Response(200, content=HTML_PLANALTO)
        )

        dados = await _consultar(artigo="8")

        assert dados["revogado"] is False
        assert "VIGENTE" in dados["situacao"].upper()

    async def test_lista_de_um_elemento_nao_quebra_o_parser(self, respx_mock):
        """
        XML convertido em JSON colapsa lista de um elemento em dict. A norma
        nunca alterada é justamente a que quebraria o parser ingênuo.
        """
        respx_mock.get(url__startswith=SENADO).mock(
            return_value=httpx.Response(200, json=payload_senado_sem_alteracoes())
        )
        respx_mock.get(url__startswith=PLANALTO).mock(
            return_value=httpx.Response(200, content=HTML_PLANALTO)
        )

        dados = await _consultar()

        assert dados["revogado"] is False
        assert dados.get("erro_vigencia") is None


class TestTextoConsolidado:
    async def test_recorta_o_artigo_pedido(self, respx_mock):
        respx_mock.get(url__startswith=SENADO).mock(
            return_value=httpx.Response(200, json=payload_senado_sem_alteracoes())
        )
        respx_mock.get(url__startswith=PLANALTO).mock(
            return_value=httpx.Response(200, content=HTML_PLANALTO)
        )

        dados = await _consultar(artigo="37")

        assert dados["texto_obtido"] is True
        assert "investidura em cargo" in dados["texto"]
        # Não pode vazar o artigo vizinho.
        assert "Mais um artigo posterior" not in dados["texto"]


class TestDegradacaoIndependente:
    async def test_senado_fora_nao_impede_o_texto(self, respx_mock):
        """Texto sem vigência ainda é resposta útil."""
        respx_mock.get(url__startswith=SENADO).mock(return_value=httpx.Response(503))
        respx_mock.get(url__startswith=PLANALTO).mock(
            return_value=httpx.Response(200, content=HTML_PLANALTO)
        )

        dados = await _consultar()

        assert dados.get("erro_vigencia")
        assert dados["texto_obtido"] is True

    async def test_planalto_fora_nao_impede_a_vigencia(self, respx_mock):
        """Saber que está revogado já é resposta útil sem o texto."""
        respx_mock.get(url__startswith=SENADO).mock(
            return_value=httpx.Response(200, json=payload_senado_artigo_revogado())
        )
        respx_mock.get(url__startswith=PLANALTO).mock(return_value=httpx.Response(404))

        dados = await _consultar()

        assert dados["revogado"] is True
        assert dados["texto_obtido"] is False
        assert dados.get("erro_texto")

    async def test_as_duas_fora_devolvem_instrucao_e_nao_ficha_vazia(self, respx_mock):
        """
        Ficha vazia com "✓" convidaria o modelo a citar uma lei que não existe.
        Vazio é lido como licença para completar de memória.
        """
        respx_mock.get(url__startswith=SENADO).mock(return_value=httpx.Response(503))
        respx_mock.get(url__startswith=PLANALTO).mock(return_value=httpx.Response(503))

        dados = await _consultar()
        renderizado = formatar_norma(dados)

        assert "não foi possível apurar" in renderizado
        assert "NÃO reproduza" in renderizado
        assert "NÃO afirme que está vigente" in renderizado


class TestRenderizacao:
    async def test_revogado_leva_aviso_explicito(self, respx_mock):
        respx_mock.get(url__startswith=SENADO).mock(
            return_value=httpx.Response(200, json=payload_senado_artigo_revogado())
        )
        respx_mock.get(url__startswith=PLANALTO).mock(
            return_value=httpx.Response(200, content=HTML_PLANALTO)
        )

        renderizado = formatar_norma(await _consultar())

        assert "🚫" in renderizado
        assert "REVOGADO" in renderizado
        assert "Não pode servir de fundamento" in renderizado

    async def test_vigente_traz_texto_e_fonte(self, respx_mock):
        respx_mock.get(url__startswith=SENADO).mock(
            return_value=httpx.Response(200, json=payload_senado_sem_alteracoes())
        )
        respx_mock.get(url__startswith=PLANALTO).mock(
            return_value=httpx.Response(200, content=HTML_PLANALTO)
        )

        renderizado = formatar_norma(await _consultar())

        assert "TEXTO CONSOLIDADO (Planalto)" in renderizado
        assert "fonte do texto:" in renderizado
        assert "URN oficial:" in renderizado

    async def test_alteracoes_repetidas_sao_deduplicadas(self, respx_mock):
        """
        A mesma norma alteradora aparece uma vez por dispositivo atingido; sem
        deduplicar, o art. 37 da CF listaria a EC 19 quatro vezes e a lista
        deixaria de informar.
        """
        payload = payload_senado_artigo_revogado()
        disp = payload["DetalheDocumento"]["documentos"]["documento"]["disps"]["disp"][0]
        disp["refs"]["ref"] = [
            {"comentario": "Revogação", "dispositivo": "Lei nº 9.527 de 1997, Art. 3"},
            {"comentario": "Revogação", "dispositivo": "Lei nº 9.527 de 1997, Art. 3"},
        ]

        respx_mock.get(url__startswith=SENADO).mock(
            return_value=httpx.Response(200, json=payload)
        )
        respx_mock.get(url__startswith=PLANALTO).mock(
            return_value=httpx.Response(200, content=HTML_PLANALTO)
        )

        dados = await _consultar()

        assert len(dados["alteracoes"]) == 1


class TestNormaInexistente:
    """
    A base oficial respondeu e não há norma federal com aquele número e ano.

    É fato apurado, não indisponibilidade — e quase sempre significa citação
    inventada. A primeira medição real pegou `Lei 4.500/2022`; a Lei 4.500 é de
    1964.
    """

    async def test_norma_ausente_e_marcada_como_inexistente(self, respx_mock):
        # Payload vazio: a API respondeu 200 sem documento algum.
        respx_mock.get(url__startswith=SENADO).mock(
            return_value=httpx.Response(200, json={"DetalheDocumento": {"documentos": {}}})
        )
        respx_mock.get(url__startswith=PLANALTO).mock(return_value=httpx.Response(404))

        dados = await _consultar("Lei 4.500/2022", "1")

        assert dados["norma_encontrada"] is False

    async def test_fonte_fora_nao_e_confundida_com_inexistente(self, respx_mock):
        """
        `None` é "não sabemos"; `False` é "não existe". Colapsá-los faria o
        relatório acusar invenção sempre que o Senado estivesse instável.
        """
        respx_mock.get(url__startswith=SENADO).mock(return_value=httpx.Response(503))
        respx_mock.get(url__startswith=PLANALTO).mock(return_value=httpx.Response(503))

        dados = await _consultar("Lei 8.112/1990", "37")

        assert dados["norma_encontrada"] is None

    async def test_aviso_ao_modelo_e_mais_forte_que_indisponibilidade(self, respx_mock):
        respx_mock.get(url__startswith=SENADO).mock(
            return_value=httpx.Response(200, json={"DetalheDocumento": {"documentos": {}}})
        )
        respx_mock.get(url__startswith=PLANALTO).mock(return_value=httpx.Response(404))

        renderizado = formatar_norma(await _consultar("Lei 4.500/2022", "1"))

        assert "NORMA NÃO LOCALIZADA" in renderizado
        assert "NÃO cite esta norma" in renderizado
        # Não pode sugerir que é só instabilidade da fonte.
        assert "não foi possível apurar" not in renderizado
