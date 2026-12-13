"""
Recorte de artigo no texto consolidado do Planalto.

Trava a grafia de milhar ("Art. 1.009." no CPC e no CC): a citação chega como
"1009" ou "1.009", e antes nenhuma das duas casava — o texto do artigo nunca
era obtido para dispositivos a partir do art. 1.000.
"""

from __future__ import annotations

import pytest

from subjective_question_generation.research.sources.planalto import TextoNorma

pytestmark = pytest.mark.unit

TEXTO = (
    "Art. 5º Todos são iguais.\n"
    "Art. 12. Doze.\n"
    "Art. 121. Matar alguém.\n"
    "Art. 121-B. Feminicídio.\n"
    "Art. 1.009. Da sentença cabe apelação.\n"
    "Art. 1.010. A apelação será interposta.\n"
)


@pytest.fixture
def norma() -> TextoNorma:
    return TextoNorma(titulo="t", texto=TEXTO, url="u")


@pytest.mark.parametrize(
    "numero, inicio",
    [
        ("1009", "Art. 1.009."),
        ("1.009", "Art. 1.009."),
        ("1010", "Art. 1.010."),
        ("121", "Art. 121."),
        ("121-B", "Art. 121-B."),
        ("12", "Art. 12."),
        ("5", "Art. 5º"),
    ],
)
def test_recorta_o_artigo_certo(norma, numero, inicio):
    assert norma.artigo(numero).startswith(inicio)


@pytest.mark.parametrize("numero", ["55", "100", "10090"])
def test_nao_confunde_artigo_vizinho(norma, numero):
    assert norma.artigo(numero) is None
