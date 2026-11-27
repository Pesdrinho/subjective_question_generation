"""
Nota da correção (`grading/aggregation.py`).

A nota é aritmética sobre os conceitos — e a aritmética é o único lugar em que
um erro não tem desculpa. Os casos abaixo fixam a fórmula com números feitos à
mão, as exclusões (que saem do numerador E do denominador) e as defesas contra
conceito fora da escala.
"""

from __future__ import annotations

import pytest

from subjective_question_generation.grading import aggregation as A
from subjective_question_generation.grading.aggregation import calcular_nota
from subjective_question_generation.grading.models import (
    AvaliacaoQuesito,
    NotaCorrecao,
    OrigemQuesito,
    SituacaoQuesito,
)

pytestmark = pytest.mark.unit

FIXO = OrigemQuesito.FIXO
ESP = OrigemQuesito.ESPECIFICO
OBSERVACAO_PADRAO = NotaCorrecao.model_fields["observacao"].default


def av(
    id_: str,
    conceito: int | None,
    maximo: int = 4,
    peso: float = 1.0,
    origem: OrigemQuesito = ESP,
    situacao: SituacaoQuesito = SituacaoQuesito.AVALIADO,
) -> AvaliacaoQuesito:
    return AvaliacaoQuesito(
        id=id_,
        nome=id_,
        origem=origem,
        situacao=situacao,
        conceito=conceito,
        conceito_maximo=maximo,
        peso=peso,
    )


@pytest.fixture
def avisos():
    capturados: list[str] = []
    sink = A.logger.add(capturados.append, level="WARNING")
    yield capturados
    A.logger.remove(sink)


class TestFormula:
    def test_media_simples_sem_pesos(self):
        nota = calcular_nota([av("E01", 4), av("E02", 2)])
        assert nota is not None
        assert nota.nota_final == 7.5  # (1,0 + 0,5) / 2 × 10
        assert nota.percentual == 75.0
        assert nota.nota_maxima == 10.0

    def test_media_ponderada_com_binarios(self):
        # (1·3 + 0,5·3 + 1·0,25 + 0·0,25) / (3 + 3 + 0,25 + 0,25) = 4,75 / 6,5
        avaliacoes = [
            av("E01", 4, peso=3.0),
            av("E02", 2, peso=3.0),
            av("F01", 1, maximo=1, peso=0.25, origem=FIXO),
            av("F02", 0, maximo=1, peso=0.25, origem=FIXO),
        ]
        nota = calcular_nota(avaliacoes)
        assert nota.nota_final == round(4.75 / 6.5 * 10, 2) == 7.31
        assert nota.percentual == 73.08

    def test_binario_e_0_a_4_com_mesmo_peso_pesam_igual(self):
        a = calcular_nota([av("F01", 1, maximo=1, origem=FIXO), av("E01", 0)])
        b = calcular_nota([av("F01", 0, maximo=1, origem=FIXO), av("E01", 4)])
        assert a.nota_final == b.nota_final == 5.0

    def test_escala_customizada(self):
        nota = calcular_nota([av("E01", 3), av("E02", 4)], nota_maxima=5.0)
        assert nota.nota_final == 4.38  # 0,875 × 5 = 4,375
        assert nota.nota_maxima == 5.0
        assert nota.percentual == 87.5

    def test_arredonda_a_duas_casas(self):
        nota = calcular_nota([av("E01", 1), av("E02", 1), av("E03", 0)])
        assert nota.nota_final == 1.67  # 0,5/3 × 10 = 1,666…
        assert nota.percentual == 16.67

    def test_tudo_certo_e_tudo_errado(self):
        assert calcular_nota([av("E01", 4), av("F01", 1, maximo=1, origem=FIXO)]).nota_final == 10
        assert calcular_nota([av("E01", 0), av("F01", 0, maximo=1, origem=FIXO)]).nota_final == 0

    def test_nota_maxima_invalida(self):
        with pytest.raises(ValueError):
            calcular_nota([av("E01", 4)], nota_maxima=0)


class TestExclusoes:
    @pytest.mark.parametrize(
        "situacao",
        [SituacaoQuesito.NAO_APLICA, SituacaoQuesito.NAO_AVALIAVEL, SituacaoQuesito.FALHOU],
    )
    def test_saem_do_numerador_e_do_denominador(self, situacao):
        # Se só saíssem do numerador, a nota seria 5,0 (4/4 ÷ 2).
        avaliacoes = [av("E01", 4), av("E02", None, peso=10.0, situacao=situacao)]
        nota = calcular_nota(avaliacoes)
        assert nota.nota_final == 10.0
        assert nota.quesitos_considerados == 1
        assert nota.quesitos_excluidos == 1

    def test_conceito_preenchido_em_situacao_nao_avaliada_nao_conta(self):
        # Defesa: o grader não deveria fazer isso, mas se fizer, a situação manda.
        avaliacoes = [av("E01", 4), av("E02", 0, situacao=SituacaoQuesito.NAO_APLICA)]
        assert calcular_nota(avaliacoes).nota_final == 10.0

    def test_avaliado_sem_conceito_nao_conta(self):
        nota = calcular_nota([av("E01", 2), av("E02", None)])
        assert nota.nota_final == 5.0
        assert nota.quesitos_excluidos == 1

    def test_nenhum_quesito_conta_devolve_none(self):
        assert calcular_nota([]) is None
        assert (
            calcular_nota(
                [
                    av("F01", None, situacao=SituacaoQuesito.NAO_AVALIAVEL, origem=FIXO),
                    av("E01", None, situacao=SituacaoQuesito.FALHOU),
                ]
            )
            is None
        )

    def test_peso_invalido_sai_da_conta(self, avisos):
        # AvaliacaoQuesito não valida o peso; a agregação é a última barreira.
        nota = calcular_nota([av("E01", 4), av("E02", 0, peso=0.0)])
        assert nota.nota_final == 10.0
        assert nota.quesitos_considerados == 1
        assert any("peso 0.0 inválido" in a for a in avisos)

    def test_conceito_maximo_zero_sai_da_conta(self, avisos):
        nota = calcular_nota([av("E01", 2), av("E02", 0, maximo=0)])
        assert nota.nota_final == 5.0
        assert any("conceito_maximo=0" in a for a in avisos)


class TestClamp:
    def test_conceito_acima_do_maximo_e_rebaixado(self, avisos):
        nota = calcular_nota([av("E01", 7), av("E02", 0)])
        assert nota.nota_final == 5.0  # 7 → 4
        assert any("conceito 7 fora de [0, 4]" in a for a in avisos)

    def test_conceito_negativo_vira_zero(self, avisos):
        nota = calcular_nota([av("E01", -3), av("E02", 4)])
        assert nota.nota_final == 5.0
        assert any("ajustado para 0" in a for a in avisos)

    def test_binario_com_conceito_4(self, avisos):
        nota = calcular_nota([av("F01", 4, maximo=1, origem=FIXO)])
        assert nota.nota_final == 10.0
        assert nota.nota_final <= nota.nota_maxima

    def test_nota_nunca_passa_do_maximo(self):
        avaliacoes = [av(f"E{i:02d}", 99, peso=0.1 * i) for i in range(1, 30)]
        nota = calcular_nota(avaliacoes, nota_maxima=7.3)
        assert nota.nota_final == 7.3
        assert nota.percentual == 100.0


class TestFormaEConteudo:
    def test_separadas_na_mesma_escala(self):
        avaliacoes = [
            av("F01", 1, maximo=1, peso=0.25, origem=FIXO),
            av("F02", 0, maximo=1, peso=0.25, origem=FIXO),
            av("E01", 4, peso=3.0),
            av("E02", 1, peso=3.0),
        ]
        nota = calcular_nota(avaliacoes)
        assert nota.nota_forma == 5.0
        assert nota.nota_conteudo == 6.25  # (1 + 0,25) / 2 × 10
        # A final é a média ponderada de tudo — não a média das duas parciais.
        assert nota.nota_final == round((0.25 + 3 + 0.75) / 6.5 * 10, 2) == 6.15

    def test_pesos_valem_dentro_de_cada_parcial(self):
        avaliacoes = [
            av("F01", 1, maximo=1, peso=1.0, origem=FIXO),
            av("F02", 0, maximo=1, peso=3.0, origem=FIXO),
        ]
        assert calcular_nota(avaliacoes).nota_forma == 2.5

    def test_sem_especificos_nota_conteudo_none(self):
        nota = calcular_nota([av("F01", 1, maximo=1, origem=FIXO)])
        assert nota.nota_conteudo is None
        assert nota.nota_forma == 10.0

    def test_sem_fixos_avaliaveis_nota_forma_none(self):
        nota = calcular_nota(
            [av("F01", None, origem=FIXO, situacao=SituacaoQuesito.NAO_AVALIAVEL), av("E01", 2)]
        )
        assert nota.nota_forma is None
        assert nota.nota_conteudo == 5.0
        assert nota.quesitos_excluidos == 1


class TestObservacaoNotaParcial:
    def test_sem_falhas_mantem_observacao_padrao(self):
        assert calcular_nota([av("E01", 4)]).observacao == OBSERVACAO_PADRAO

    def test_metade_exata_nao_e_parcial(self):
        avaliacoes = [av("E01", 4), av("E02", None, situacao=SituacaoQuesito.FALHOU)]
        assert calcular_nota(avaliacoes).observacao == OBSERVACAO_PADRAO

    def test_mais_da_metade_dos_especificos_falhou(self, avisos):
        avaliacoes = [
            av("E01", 4),
            av("E02", None, situacao=SituacaoQuesito.FALHOU),
            av("E03", None, situacao=SituacaoQuesito.FALHOU),
            av("F01", 1, maximo=1, origem=FIXO),
        ]
        nota = calcular_nota(avaliacoes)
        assert nota.observacao.startswith(OBSERVACAO_PADRAO)
        assert "Nota parcial: 2 de 3 quesitos de conteúdo" in nota.observacao
        assert any("nota parcial" in a for a in avisos)

    def test_falhas_de_fixos_nao_disparam_aviso(self):
        avaliacoes = [
            av("E01", 4),
            av("F01", None, maximo=1, origem=FIXO, situacao=SituacaoQuesito.FALHOU),
            av("F02", None, maximo=1, origem=FIXO, situacao=SituacaoQuesito.FALHOU),
        ]
        assert calcular_nota(avaliacoes).observacao == OBSERVACAO_PADRAO

    def test_nao_aplica_nao_conta_como_falha(self):
        avaliacoes = [
            av("E01", 4),
            av("E02", None, situacao=SituacaoQuesito.NAO_APLICA),
            av("E03", None, situacao=SituacaoQuesito.NAO_APLICA),
        ]
        assert calcular_nota(avaliacoes).observacao == OBSERVACAO_PADRAO


class TestContagem:
    def test_considerados_mais_excluidos_e_o_total(self):
        avaliacoes = [
            av("F01", None, origem=FIXO, situacao=SituacaoQuesito.NAO_AVALIAVEL),
            av("F02", 1, maximo=1, origem=FIXO),
            av("F03", None, maximo=1, origem=FIXO, situacao=SituacaoQuesito.NAO_APLICA),
            av("E01", 3),
            av("E02", None, situacao=SituacaoQuesito.FALHOU),
        ]
        nota = calcular_nota(avaliacoes)
        assert nota.quesitos_considerados == 2
        assert nota.quesitos_excluidos == 3
        assert nota.quesitos_considerados + nota.quesitos_excluidos == len(avaliacoes)
