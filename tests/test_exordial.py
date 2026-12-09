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


class _FonteVazia:
    """Fonte sem resultado e sem rede, para isolar a Exordial no orquestrador."""

    configurado = True
    tribunais = ("stf", "stj")
    chamadas_rede = 0

    def __init__(self) -> None:
        self.consultas: list[str] = []

    async def buscar_acordaos(self, consulta, **_k):
        self.consultas.append(consulta)
        raise SourceEmptyError("fonte", consulta)

    async def buscar_decisoes(self, consulta, **_k):
        self.consultas.append(consulta)
        raise SourceEmptyError("fonte", consulta)

    async def buscar_normas(self, consulta, **_k):
        raise SourceEmptyError("fonte", consulta)

    async def fechar(self) -> None:
        return None


def _orquestrador(exordial, stj=None, jurisprudencias=None):
    from subjective_question_generation.research.orchestrator import ResearchOrchestrator

    datajud = _FonteVazia()
    datajud.configurado = False
    return ResearchOrchestrator(
        stj=stj or _FonteVazia(),
        datajud=datajud,
        senado=_FonteVazia(),
        jurisprudencias=jurisprudencias or _FonteVazia(),
        planalto=_FonteVazia(),
        exordial=exordial,
    )


def _acordao(evidence_id: str):
    from subjective_question_generation.models.evidence import EvidenceItem

    return EvidenceItem(
        evidence_id=evidence_id,
        source_type="judgment",
        authority_level="secondary",
        verification_status="retrieved",
        full_text="Agravo de instrumento e taxatividade mitigada. " * 30,
    )


class TestOrquestradorComExordial:
    async def test_ligada_entra_no_bundle_por_tribunal_sem_detalhe(self, tmp_path):
        def handler(request):
            assert "/jurisprudencias/" not in request.url.path  # nunca o detalhe
            tribunal = request.url.path.split("/")[-2]
            registro = {**REGISTRO, "id": f"id-{tribunal}", "tribunal_code": tribunal}
            return _ok({"items": [registro]})

        cliente, chamadas = _cliente(handler, tmp_path, tribunais=("stj", "stf"))
        orq = _orquestrador(cliente)

        bundle, rel = await orq.montar_bundle(
            "Direito Processual Civil agravo de instrumento taxatividade",
            discipline="Direito Processual Civil",
            consulta_jurisprudencia="agravo de instrumento taxatividade mitigada",
        )
        await cliente.fechar()

        assert len(chamadas) == 2  # uma busca por tribunal, nenhuma de detalhe
        consulta = "agravo de instrumento taxatividade mitigada"
        assert all(c.url.params["q"] == consulta for c in chamadas)
        assert {"Exordial[stj]", "Exordial[stf]"} <= set(rel.fontes_consultadas)
        assert len([i for i in bundle.items if i.evidence_id.startswith("EXORDIAL:")]) == 2

    async def test_desligada_e_pulada_sem_requisicao(self, tmp_path):
        def handler(_request):
            raise AssertionError("não deveria chamar a API")

        cliente, chamadas = _cliente(handler, tmp_path, habilitada=False)
        stj = _FonteVazia()

        async def um_acordao(consulta, **_k):
            return [_acordao("STJ:1")]

        stj.buscar_acordaos = um_acordao
        orq = _orquestrador(cliente, stj=stj)

        _bundle, rel = await orq.montar_bundle(
            "x",
            discipline="Direito Processual Civil",
            consulta_jurisprudencia="agravo de instrumento",
        )

        assert chamadas == []
        assert not any(f.startswith("Exordial[") for f in rel.fontes_consultadas)

    async def test_stj_dados_abertos_recebe_so_a_consulta_material(self, tmp_path):
        """Sem a disciplina: "direito" e "processo" casavam com qualquer acórdão longo."""
        from subjective_question_generation.research.evidence_builder import (
            EvidenceBuilderError,
        )

        cliente, _ = _cliente(lambda _r: _ok({"items": []}), tmp_path, habilitada=False)
        stj = _FonteVazia()
        orq = _orquestrador(cliente, stj=stj)

        with pytest.raises(EvidenceBuilderError):
            await orq.montar_bundle(
                "Direito Processual Civil agravo de instrumento cabimento rol taxativo",
                discipline="Direito Processual Civil",
                consulta_jurisprudencia="taxatividade mitigada agravo",
            )

        assert stj.consultas[0] == "taxatividade mitigada agravo"

    async def test_jurisprudencias_ai_nao_para_no_primeiro_tribunal(self, tmp_path):
        cliente, _ = _cliente(lambda _r: _ok({"items": []}), tmp_path, habilitada=False)
        jai = _FonteVazia()

        async def sempre_um(consulta, *, tribunal, **_k):
            jai.consultas.append(tribunal)
            return [_acordao(f"JAI:{tribunal}")]

        jai.buscar_decisoes = sempre_um
        orq = _orquestrador(cliente, jurisprudencias=jai)

        bundle, _ = await orq.montar_bundle(
            "x", discipline="Direito Processual Civil", consulta_jurisprudencia="agravo"
        )

        assert jai.consultas == ["stf", "stj"]
        assert {"JAI:stf", "JAI:stj"} <= {i.evidence_id for i in bundle.items}
