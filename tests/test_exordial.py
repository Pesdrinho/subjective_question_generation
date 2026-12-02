"""
Cliente da Exordial: flag, teto de custo, motivos de erro e conversão.

Nenhum teste vai à rede: o transporte HTTP é falso e registra cada chamada,
o que permite afirmar o que mais importa aqui — que nada sai com a flag
desligada e que o teto de chamadas faturáveis nunca é ultrapassado.
"""

from __future__ import annotations

import httpx
import pytest

from subjective_question_generation.research.sources.exordial import (
    BASE,
    ExordialClient,
    jurisprudencia_para_evidencia,
)
from subjective_question_generation.tools.exceptions import (
    SourceEmptyError,
    SourceUnavailableError,
)

# Registro sintético no formato documentado da API (sem dado real).
REGISTRO = {
    "id": "abc123",
    "tribunal_code": "stj",
    "numero_numero": "REsp 0000000/XX",
    "ementa": "PROCESSUAL CIVIL. <em>AGRAVO DE INSTRUMENTO</em>. Taxatividade mitigada.",
    "data_publicacao": "2024-05-10",
    "departamento_do_tribunal": "Corte Especial",
    "nome_do_julgador": "Min. Relator Ficticio",
}


def _cliente(handler, tmp_path, **kwargs) -> tuple[ExordialClient, list[httpx.Request]]:
    chamadas: list[httpx.Request] = []

    def registrar(request: httpx.Request) -> httpx.Response:
        chamadas.append(request)
        return handler(request)

    http = httpx.AsyncClient(transport=httpx.MockTransport(registrar))
    padrao = {"chave": "chave-sintetica", "habilitada": True, "cache_dir": tmp_path}
    padrao.update(kwargs)
    return ExordialClient(client=http, **padrao), chamadas


def _ok(payload, **headers) -> httpx.Response:
    return httpx.Response(200, json=payload, headers=headers)


class TestFlagEChave:
    async def test_flag_desligada_nao_faz_requisicao(self, tmp_path):
        cliente, chamadas = _cliente(lambda r: _ok([REGISTRO]), tmp_path, habilitada=False)
        assert not cliente.configurado
        with pytest.raises(SourceUnavailableError, match="EXORDIAL_HABILITADA"):
            await cliente.buscar("agravo de instrumento")
        assert chamadas == []

    async def test_sem_chave_nao_faz_requisicao(self, tmp_path):
        cliente, chamadas = _cliente(lambda r: _ok([REGISTRO]), tmp_path, chave="")
        assert not cliente.configurado
        with pytest.raises(SourceUnavailableError, match="EXORDIAL_API_KEY"):
            await cliente.buscar("agravo de instrumento")
        assert chamadas == []

    def test_padrao_e_desligado(self, monkeypatch):
        monkeypatch.delenv("EXORDIAL_HABILITADA", raising=False)
        monkeypatch.setenv("EXORDIAL_API_KEY", "x")
        assert not ExordialClient().configurado


class TestBusca:
    async def test_envia_bearer_e_consulta(self, tmp_path):
        cliente, chamadas = _cliente(lambda r: _ok({"data": [REGISTRO]}), tmp_path)
        itens = await cliente.buscar("agravo de instrumento", tribunal="STJ")
        assert len(itens) == 1
        req = chamadas[0]
        assert str(req.url).startswith(f"{BASE}/tribunals/stj/jurisprudencias")
        assert req.url.params["q"] == "agravo de instrumento"
        assert req.headers["Authorization"] == "Bearer chave-sintetica"

    async def test_vazio_e_source_empty(self, tmp_path):
        cliente, _ = _cliente(lambda r: _ok([]), tmp_path)
        with pytest.raises(SourceEmptyError):
            await cliente.buscar("tema inexistente")

    async def test_cache_nao_cobra_duas_vezes(self, tmp_path):
        cliente, chamadas = _cliente(lambda r: _ok([REGISTRO]), tmp_path)
        await cliente.buscar("agravo")
        await cliente.buscar("agravo")
        assert len(chamadas) == 1
        assert cliente.consumo.chamadas_faturaveis == 1


class TestTetoDeCusto:
    async def test_recusa_passar_do_teto(self, tmp_path):
        cliente, chamadas = _cliente(lambda r: _ok([REGISTRO]), tmp_path, max_chamadas=2)
        await cliente.buscar("tema um")
        await cliente.buscar("tema dois")
        with pytest.raises(SourceUnavailableError, match="teto de 2"):
            await cliente.buscar("tema tres")
        assert len(chamadas) == 2
        assert cliente.orcamento_restante == 0

    async def test_detalhe_conta_no_teto(self, tmp_path):
        cliente, chamadas = _cliente(lambda r: _ok(REGISTRO), tmp_path, max_chamadas=1)
        await cliente.detalhar("abc123", tribunal="stj")
        with pytest.raises(SourceUnavailableError, match="teto"):
            await cliente.buscar("outro tema")
        assert len(chamadas) == 1

    async def test_listar_tribunais_nao_e_faturavel(self, tmp_path):
        cliente, _ = _cliente(lambda r: _ok([{"code": "stj"}]), tmp_path, max_chamadas=1)
        await cliente.listar_tribunais()
        assert cliente.consumo.chamadas_faturaveis == 0
        assert cliente.orcamento_restante == 1

    async def test_le_cabecalhos_de_custo(self, tmp_path):
        cliente, _ = _cliente(
            lambda r: _ok(
                [REGISTRO],
                **{
                    "X-Billable-Units": "1",
                    "X-Credits-Charged": "0.15",
                    "X-RateLimit-Limit": "60",
                    "X-RateLimit-Remaining": "59",
                },
            ),
            tmp_path,
        )
        await cliente.buscar("agravo")
        assert cliente.consumo.creditos_cobrados == pytest.approx(0.15)
        assert cliente.consumo.restante == 59
        assert "1 chamada" in cliente.consumo.resumo()


class TestErros:
    @pytest.mark.parametrize(
        ("status", "motivo"),
        [
            (401, "inválida"),
            (402, "saldo insuficiente"),
            (429, "limite de requisições"),
            (503, "temporariamente indisponível"),
        ],
    )
    async def test_status_documentados_viram_motivo(self, tmp_path, status, motivo):
        cliente, chamadas = _cliente(lambda r: httpx.Response(status), tmp_path)
        with pytest.raises(SourceUnavailableError, match=motivo):
            await cliente.buscar("agravo")
        # Sem retry: uma tentativa só, porque cada uma pode ser cobrada.
        assert len(chamadas) == 1
        assert cliente.consumo.chamadas_faturaveis == 0

    async def test_resposta_nao_json(self, tmp_path):
        cliente, _ = _cliente(lambda r: httpx.Response(200, text="<html>"), tmp_path)
        with pytest.raises(SourceUnavailableError, match="não é JSON"):
            await cliente.buscar("agravo")


class TestConversao:
    def test_evidencia_secundaria_sem_marcacao(self):
        item = jurisprudencia_para_evidencia(
            REGISTRO, tribunal="stj", discipline="Direito Processual Civil"
        )
        assert item.evidence_id == "EXORDIAL:STJ:abc123"
        assert item.source_type == "judgment"
        assert item.authority_level == "secondary"
        assert item.verification_status == "retrieved"
        assert "<em>" not in item.full_text
        assert item.process_number == "REsp 0000000/XX"
        assert item.publication_date.isoformat() == "2024-05-10"
        assert item.metadata["content_scope"] == "summary"
        assert item.sha256

    def test_sem_ementa_e_so_descoberta(self):
        item = jurisprudencia_para_evidencia({"id": "x1"}, tribunal="stf")
        assert item.verification_status == "discovered"
        assert item.tribunal == "STF"
