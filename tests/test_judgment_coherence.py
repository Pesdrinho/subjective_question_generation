from __future__ import annotations

import pytest

from subjective_question_generation.models.evidence import EvidenceItem
from subjective_question_generation.research.judgment_coherence import (
    assess_judgment_coherence,
)


def _judgment(text: str, *, discipline_tag: str = "Direito Constitucional") -> EvidenceItem:
    return EvidenceItem(
        evidence_id="JURISAI:STF:RE 1212272 ED",
        source_type="judgment",
        authority_level="secondary",
        verification_status="retrieved",
        title="RE 1212272 ED",
        full_text=text,
        discipline=discipline_tag,
        tribunal="STF",
        process_number="RE 1212272 ED",
    )


@pytest.mark.unit
def test_confirma_materia_e_tema_pelo_texto_recuperado():
    item = _judgment(
        "Direito constitucional. Repercussão geral. Liberdade religiosa e autodeterminação. "
        "Pessoa adulta e capaz pode recusar transfusão de sangue por ser testemunha de Jeová."
    )

    result = assess_judgment_coherence(
        item,
        discipline="Direito Constitucional",
        query="liberdade religiosa transfusão de sangue testemunhas de jeová",
    )

    assert result.coherent is True
    assert "constitucional" in result.discipline_terms_matched
    assert result.query_coverage >= 0.8
    assert result.basis == "retrieved_title_and_full_text"


@pytest.mark.unit
def test_tag_da_materia_nao_salva_acordao_penal_incoerente():
    item = _judgment(
        "Direito penal. Dosimetria da pena pelo crime de roubo e reincidência do réu.",
        discipline_tag="Direito Constitucional",
    )

    result = assess_judgment_coherence(
        item,
        discipline="Direito Constitucional",
        query="liberdade religiosa transfusão de sangue",
    )

    assert result.coherent is False
    assert result.discipline_terms_matched == []
    assert any("não contém sinal material" in reason for reason in result.reasons)


@pytest.mark.unit
def test_mesma_materia_mas_tema_divergente_e_rejeitado():
    item = _judgment(
        "Direito constitucional. Controle de constitucionalidade e ação direta sobre concurso público."
    )

    result = assess_judgment_coherence(
        item,
        discipline="Direito Constitucional",
        query="liberdade religiosa transfusão de sangue testemunhas de jeová",
    )

    assert result.coherent is False
    assert result.discipline_terms_matched
    assert result.query_terms_matched == []
    assert any("termos materiais da consulta" in reason for reason in result.reasons)


# ---------------------------------------------------------------------------
# Casos mínimos exigidos pelo doc 07 §5 e cobertura dos vocabulários novos.
# ---------------------------------------------------------------------------

import pytest  # noqa: E402

pytestmark = pytest.mark.unit


def _julgado(texto: str, *, titulo: str = "REsp 1.234.567/SP", **metadados) -> EvidenceItem:
    return EvidenceItem(
        evidence_id="JURISAI:STJ:1234567",
        source_type="judgment",
        authority_level="secondary",
        verification_status="retrieved",
        title=titulo,
        full_text=texto,
        metadata=metadados,
    )


TEXTO_PENAL = (
    "Dosimetria da pena. O crime de roubo majorado exige o dolo específico. "
    "A tipicidade da conduta foi reconhecida, e o réu responde pelo delito "
    "em concurso material. A pena foi redimensionada."
)

TEXTO_CONSTITUCIONAL = (
    "Controle de constitucionalidade. A ADI questiona norma estadual que viola "
    "a repartição federativa de competências. Direitos fundamentais e cláusula "
    "pétrea. Repercussão geral reconhecida pelo Supremo."
)


class TestTagNaoEProva:
    """
    Lição 8 do doc de transferência: *tag é pista, não prova*. Um chunk cujo
    título era "Constituição Federal — art. 5º, VI" chegou marcado como
    `tipo=jurisprudencia`. A identidade explícita precisa prevalecer.
    """

    def test_tag_constitucional_com_conteudo_penal_e_rejeitada(self):
        """O teste de regressão obrigatório do doc 01 §3."""
        item = _julgado(TEXTO_PENAL, discipline="Direito Constitucional",
                        area="Direito Constitucional", tipo="jurisprudencia")

        r = assess_judgment_coherence(item, discipline="Direito Constitucional",
                                      query="controle de constitucionalidade")

        assert r.coherent is False
        assert r.reasons

    def test_tag_errada_com_conteudo_certo_e_aceita(self):
        """A tag não pode reprovar o que o conteúdo aprova."""
        item = _julgado(TEXTO_PENAL, discipline="Direito Tributário", tipo="doutrina")

        r = assess_judgment_coherence(item, discipline="Direito Penal",
                                      query="dosimetria da pena dolo")

        assert r.coherent is True

    def test_avaliacao_nao_le_as_tags(self):
        """
        Mesmo texto, tags opostas: o veredicto tem que ser idêntico. Se diferir,
        alguma tag está entrando no cálculo.
        """
        base = dict(discipline="Direito Penal", query="dosimetria da pena dolo")

        com_tag_certa = assess_judgment_coherence(
            _julgado(TEXTO_PENAL, discipline="Direito Penal", tipo="jurisprudencia"), **base
        )
        com_tag_errada = assess_judgment_coherence(
            _julgado(TEXTO_PENAL, discipline="Direito Ambiental", tipo="doutrina"), **base
        )

        assert com_tag_certa.coherent == com_tag_errada.coherent


class TestTemaEDisciplina:
    def test_materia_certa_mas_tema_diferente_e_rejeitada(self):
        item = _julgado(TEXTO_PENAL)

        r = assess_judgment_coherence(
            item, discipline="Direito Penal",
            query="prescrição da pretensão executória superveniente à sentença",
        )

        assert r.coherent is False

    def test_disciplina_concorrente_forte_rejeita(self):
        """Cobertura limítrofe com sinal forte de outra matéria."""
        item = _julgado(TEXTO_CONSTITUCIONAL)

        r = assess_judgment_coherence(
            item, discipline="Direito Penal", query="crime de responsabilidade"
        )

        assert r.coherent is False

    def test_acordao_sem_texto_e_rejeitado(self):
        """Sem texto não há o que avaliar — e snippet vazio não vira aderência."""
        item = _julgado("")

        r = assess_judgment_coherence(item, discipline="Direito Penal", query="dolo")

        assert r.coherent is False


class TestVocabulariosNovos:
    """As 4 matérias que o serviço oral não cobria, escritas na F3."""

    @pytest.mark.parametrize(
        ("disciplina", "texto", "consulta"),
        [
            (
                "Direito Processual Penal",
                "Prisão preventiva decretada sem fundamentação idônea. O habeas corpus "
                "foi concedido. Nulidade processual penal reconhecida na cadeia de custódia.",
                "prisão preventiva fundamentação habeas corpus",
            ),
            (
                "Direito Eleitoral",
                "Registro de candidatura indeferido por inelegibilidade da Lei da Ficha "
                "Limpa. Propaganda eleitoral irregular e abuso de poder econômico "
                "reconhecidos pelo TSE.",
                "inelegibilidade registro de candidatura propaganda eleitoral",
            ),
            (
                "Direito da Seguridade Social",
                "Benefício assistencial do LOAS. O salário de contribuição e a carência "
                "foram apurados no RGPS. Contribuição previdenciária devida ao custeio "
                "da seguridade social.",
                "benefício assistencial carência salário de contribuição",
            ),
            (
                "Direito Internacional Público e Privado",
                "Homologação de sentença estrangeira. A carta rogatória observou a "
                "cooperação jurídica internacional prevista em tratado. Imunidade de "
                "jurisdição afastada.",
                "homologação de sentença estrangeira carta rogatória tratado",
            ),
        ],
    )
    def test_vocabulario_reconhece_a_materia(self, disciplina, texto, consulta):
        r = assess_judgment_coherence(_julgado(texto), discipline=disciplina, query=consulta)

        assert r.coherent is True, r.reasons

    def test_toda_materia_do_servico_tem_vocabulario(self):
        """
        Matéria sem entrada não é filtrada — o comportamento é intencional, mas
        significa que o acórdão pode vir de outra matéria. A cobertura importa.
        """
        from subjective_question_generation.utils.constants import (
            MATERIAS,
            TERMOS_POR_MATERIA,
        )

        assert set(MATERIAS) == set(TERMOS_POR_MATERIA)
