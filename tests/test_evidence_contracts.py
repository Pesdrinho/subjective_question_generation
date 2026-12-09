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


def bundle(items=None, **over) -> EvidenceBundle:
    items = items or [item_corpus()]
    dados = {
        "bundle_id": "bundle-1",
        "discipline": "Direito Administrativo",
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


@pytest.mark.unit
class TestEvidenceBundle:
    def test_bundle_valido(self):
        b = bundle()
        assert [i.evidence_id for i in b.items] == ["REsp 1.071.741"]
        assert b.palavras_totais == len(TEXTO.split())

    def test_bundle_nao_elege_item_principal(self):
        """Todas as fontes têm o mesmo peso: o bundle não tem âncora nem política."""
        b = bundle(items=[item_corpus(), item_oficial()])
        assert not hasattr(b, "anchor")
        assert "anchor_evidence_id" not in EvidenceBundle.model_fields
        assert "policy" not in EvidenceBundle.model_fields
        assert [i.evidence_id for i in b.itens_com_texto] == ["REsp 1.071.741", "REsp 9.999.999"]

    def test_bundle_vazio_e_rejeitado(self):
        with pytest.raises(ValidationError):
            EvidenceBundle(bundle_id="b", discipline="Direito Civil", items=[])

    def test_evidence_id_duplicado_e_rejeitado(self):
        with pytest.raises(ValidationError, match="duplicado"):
            bundle(items=[item_corpus("mesmo"), item_corpus("mesmo")])

    def test_item_sem_texto_fica_fora_do_material(self):
        vazio = EvidenceItem(
            evidence_id="vazio",
            source_type="secondary",
            authority_level="secondary",
            verification_status="discovered",
        )
        b = bundle(items=[item_corpus(), vazio])
        assert [i.evidence_id for i in b.itens_com_texto] == ["REsp 1.071.741"]

    def test_bundle_antigo_com_ancora_ainda_carrega(self):
        """Bundles persistidos antes da mudança trazem `anchor_evidence_id` e `policy`."""
        antigo = {
            "bundle_id": "b-antigo",
            "discipline": "Direito Civil",
            "anchor_evidence_id": "REsp 1.071.741",
            "policy": "corpus_anchored",
            "items": [item_corpus().model_dump()],
        }
        assert EvidenceBundle.model_validate(antigo).bundle_id == "b-antigo"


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

    def test_sha256_do_item_e_estavel(self):
        """
        Se o hash mudasse a cada nó, o verificador de fonte atestaria conteúdo
        que não corresponde ao texto.
        """
        original = item_corpus()
        final = self._ciclo(original, EvidenceItem)
        assert final.sha256 == original.sha256 == sha256_de(TEXTO)

    def test_bundle_inteiro_sobrevive_a_dez_ciclos(self):
        original = bundle(items=[item_corpus(), item_oficial()])
        final = self._ciclo(original, EvidenceBundle)

        assert [i.evidence_id for i in final.items] == [i.evidence_id for i in original.items]
        assert final.palavras_totais == original.palavras_totais
        assert [i.sha256 for i in final.items] == [i.sha256 for i in original.items]

    def test_datas_sobrevivem_a_serializacao(self):
        """`retrieved_at` é datetime; `model_dump()` não o converte para str."""
        original = item_corpus()
        final = self._ciclo(original, EvidenceItem)
        assert final.retrieved_at == original.retrieved_at


@pytest.mark.unit
class TestChunkParaEvidencia:
    """
    O estado guarda `ReferenciaRAG.model_dump()`, e não o resultado cru da busca.
    Lendo só `content`/`metadata`, os trechos chegavam vazios ao bundle e
    colapsavam num único item "documento_desconhecido".
    """

    def test_le_o_formato_do_estado(self):
        from subjective_question_generation.research.evidence_builder import chunk_para_evidencia

        item = chunk_para_evidencia(
            {
                "documento_nome": "Relatorio.md",
                "conteudo_recuperado": "A responsabilidade civil do Estado é objetiva.",
                "score_similaridade": 0.82,
                "metadados": {"referencia": "RE 841.526", "disciplina": "Direito Administrativo"},
            }
        )

        assert item.evidence_id == "CORPUS:RE 841.526"
        assert item.full_text.startswith("A responsabilidade civil")
        assert item.verification_status == "retrieved"
        assert item.metadata["similarity"] == 0.82

    def test_le_o_formato_cru_da_busca(self):
        from subjective_question_generation.research.evidence_builder import chunk_para_evidencia

        item = chunk_para_evidencia(
            {"content": "Texto.", "similarity": 0.7, "metadata": {"referencia": "REsp 1"}}
        )

        assert item.evidence_id == "CORPUS:REsp 1"
        assert item.full_text == "Texto."

    def test_trechos_distintos_nao_colapsam(self):
        from subjective_question_generation.research.evidence_builder import (
            chunk_para_evidencia,
            construir_bundle,
        )

        refs = [
            {"conteudo_recuperado": f"Trecho {n} " * 40, "metadados": {"referencia": f"REsp {n}"}}
            for n in (1, 2, 3)
        ]
        bundle = construir_bundle(
            [chunk_para_evidencia(r) for r in refs], discipline="Direito Civil", verificar=False
        )

        assert len(bundle.items) == 3
