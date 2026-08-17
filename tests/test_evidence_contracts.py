"""
Contratos de evidência — invariantes que rodam no validador, não em quem consome.

Portado de `oral_question_generation/tests/test_evidence_contracts.py`. As
classes que dependem de `quality_score` e `reference_question` ficaram de fora:
elas cobrem o `publication_gate`, que por decisão de 17/08/2026 não é portado
(ver PROGRESSO.md §4).

O que estes testes protegem: um `EvidenceBundle` inválido tem que ser
irrepresentável. Quem consome o bundle é o prompt, e o prompt não tem como
checar nada — ele recebe texto formatado.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from subjective_question_generation.models.evidence import (
    EvidenceBundle,
    EvidenceItem,
    politica_vigente,
    sha256_de,
)

TEXTO = "A responsabilidade civil do Estado por omissão exige demonstração do nexo causal."


def item_corpus(evidence_id: str = "REsp 1.071.741", **over) -> EvidenceItem:
    dados = {
        "evidence_id": evidence_id,
        "source_type": "corpus_chunk",
        "authority_level": "secondary",
        "verification_status": "retrieved",
        "full_text": TEXTO,
        "title": evidence_id,
    }
    dados.update(over)
    return EvidenceItem(**dados)


def item_oficial(evidence_id: str = "REsp 9.999.999", **over) -> EvidenceItem:
    dados = {
        "evidence_id": evidence_id,
        "source_type": "judgment",
        "authority_level": "official_primary",
        "verification_status": "content_verified",
        "official_url": "https://www.stj.jus.br/acordao/123",
        "full_text": TEXTO,
        "title": evidence_id,
    }
    dados.update(over)
    return EvidenceItem(**dados)


def bundle(items=None, anchor=None, **over) -> EvidenceBundle:
    items = items or [item_corpus()]
    dados = {
        "bundle_id": "bundle-1",
        "discipline": "Direito Administrativo",
        "anchor_evidence_id": anchor or items[0].evidence_id,
        "items": items,
    }
    dados.update(over)
    return EvidenceBundle(**dados)


@pytest.mark.unit
class TestEvidenceItem:
    def test_sha256_e_calculado_a_partir_do_texto(self):
        item = item_corpus()
        assert item.sha256 == sha256_de(TEXTO)

    def test_sha256_fornecido_e_preservado(self):
        item = item_corpus(sha256="abc123")
        assert item.sha256 == "abc123"

    def test_metadado_processual_nao_pode_ser_fonte_primaria(self):
        """Resultado agregado de API não vira fundamento jurídico."""
        with pytest.raises(ValidationError, match="não é fundamento jurídico"):
            EvidenceItem(
                evidence_id="proc-1",
                source_type="process_metadata",
                authority_level="official_primary",
                verification_status="retrieved",
                official_url="https://exemplo.jus.br/proc",
                full_text=TEXTO,
            )

    @pytest.mark.parametrize("status", ["identity_verified", "content_verified"])
    def test_verificacao_exige_texto(self, status):
        """Snippet de busca não pode ser promovido a fonte verificada."""
        with pytest.raises(ValidationError, match="exige full_text"):
            EvidenceItem(
                evidence_id="x",
                source_type="judgment",
                authority_level="official_primary",
                verification_status=status,
                official_url="https://www.stj.jus.br/a",
                full_text="",
            )

    def test_fonte_primaria_exige_url_oficial(self):
        with pytest.raises(ValidationError, match="exige official_url"):
            EvidenceItem(
                evidence_id="x",
                source_type="judgment",
                authority_level="official_primary",
                verification_status="retrieved",
                full_text=TEXTO,
            )

    def test_descoberta_sem_texto_e_valida(self):
        """Descoberta é um estado legítimo: sabemos que existe, não temos o texto."""
        item = EvidenceItem(
            evidence_id="x",
            source_type="secondary",
            authority_level="secondary",
            verification_status="discovered",
        )
        assert item.full_text == ""
        assert item.sha256 == ""

    def test_apenas_primaria_verificada_serve_de_ancora_estrita(self):
        assert item_oficial().e_fonte_primaria_verificada is True
        assert item_corpus().e_fonte_primaria_verificada is False


@pytest.mark.unit
class TestEvidenceBundle:
    def test_bundle_valido(self):
        b = bundle()
        assert b.anchor.evidence_id == "REsp 1.071.741"
        assert b.palavras_totais == len(TEXTO.split())

    def test_ancora_precisa_existir_entre_os_itens(self):
        with pytest.raises(ValidationError, match="não existe entre os itens"):
            bundle(anchor="inexistente")

    def test_bundle_vazio_e_rejeitado(self):
        with pytest.raises(ValidationError):
            EvidenceBundle(
                bundle_id="b",
                discipline="Direito Civil",
                anchor_evidence_id="x",
                items=[],
            )

    def test_evidence_id_duplicado_e_rejeitado(self):
        with pytest.raises(ValidationError, match="duplicado"):
            bundle(items=[item_corpus("mesmo"), item_corpus("mesmo")])

    def test_ancora_sem_texto_e_rejeitada(self):
        vazio = EvidenceItem(
            evidence_id="vazio",
            source_type="secondary",
            authority_level="secondary",
            verification_status="discovered",
        )
        with pytest.raises(ValidationError, match="full_text vazio"):
            bundle(items=[vazio])

    def test_politica_strict_exige_ancora_oficial_verificada(self):
        with pytest.raises(ValidationError, match="política 'strict'"):
            bundle(items=[item_corpus()], policy="strict")

    def test_politica_strict_aceita_ancora_oficial(self):
        b = bundle(items=[item_oficial()], policy="strict")
        assert b.anchor.e_fonte_primaria_verificada

    def test_politica_corpus_anchored_aceita_chunk(self):
        """ADR-1: sem este nível, o pipeline não produziria nada hoje."""
        b = bundle(items=[item_corpus()], policy="corpus_anchored")
        assert b.anchor.authority_level == "secondary"

    def test_politica_padrao_vem_do_ambiente(self, monkeypatch):
        monkeypatch.setenv("EVIDENCE_POLICY", "strict")
        assert politica_vigente() == "strict"
        monkeypatch.setenv("EVIDENCE_POLICY", "valor-invalido")
        assert politica_vigente() == "corpus_anchored"

    def test_deteccao_de_fonte_primaria_no_bundle(self):
        assert bundle(items=[item_corpus()]).tem_fonte_primaria_oficial is False
        misto = bundle(items=[item_corpus(), item_oficial()])
        assert misto.tem_fonte_primaria_oficial is True
        assert len(misto.itens_por_nivel("official_primary")) == 1



@pytest.mark.unit
class TestRoundTripPeloEstadoDoLangGraph:
    """
    Risco específico DESTE repositório, que o serviço oral não tem.

    Cada nó do grafo termina em `create_state_update`, que serializa o estado
    inteiro com `model_dump()`; o LangGraph revalida com `FlowState(**d)` antes
    do nó seguinte. Um contrato que não sobrevive a esse ciclo — porque um
    validador recalcula, porque um default se refaz, porque um tipo não
    serializa — se degrada em silêncio ao longo dos 8+ nós.

    Ver PROGRESSO.md §5, desvio 2.
    """

    def _ciclo(self, modelo, classe, vezes: int = 10):
        for _ in range(vezes):
            modelo = classe(**modelo.model_dump())
        return modelo

    def test_sha256_da_ancora_e_estavel(self):
        """
        Se o hash mudasse a cada nó, o verificador de fonte atestaria conteúdo
        que não corresponde ao texto.
        """
        original = item_corpus()
        final = self._ciclo(original, EvidenceItem)
        assert final.sha256 == original.sha256 == sha256_de(TEXTO)

    def test_politica_do_bundle_nao_se_refaz_a_cada_no(self, monkeypatch):
        """
        `policy` tem `default_factory=politica_vigente`, que lê o ambiente. Se
        o default se refizesse no round-trip, uma virada de EVIDENCE_POLICY no
        meio da execução faria o nó 7 rejeitar o bundle que o nó 4 aceitou.
        """
        b = bundle(items=[item_corpus()], policy="corpus_anchored")

        monkeypatch.setenv("EVIDENCE_POLICY", "strict")
        final = self._ciclo(b, EvidenceBundle)

        assert final.policy == "corpus_anchored"

    def test_bundle_inteiro_sobrevive_a_dez_ciclos(self):
        original = bundle(items=[item_corpus(), item_oficial()], anchor="REsp 9.999.999")
        final = self._ciclo(original, EvidenceBundle)

        assert final.anchor.evidence_id == original.anchor.evidence_id
        assert final.palavras_totais == original.palavras_totais
        assert final.tem_fonte_primaria_oficial is True
        assert [i.sha256 for i in final.items] == [i.sha256 for i in original.items]

    def test_datas_sobrevivem_a_serializacao(self):
        """`retrieved_at` é datetime; `model_dump()` não o converte para str."""
        original = item_corpus()
        final = self._ciclo(original, EvidenceItem)
        assert final.retrieved_at == original.retrieved_at
