"""
Nota da correção: aritmética sobre os conceitos, nunca opinião do modelo.

    nota = Σ (conceito / conceito_máximo × peso) / Σ peso × nota_máxima

O LLM atribui conceitos; a soma é feita aqui. Pedir a nota ao modelo cria uma
segunda opinião que contradiz os conceitos que ele mesmo deu, e LLMs erram
soma ponderada (OAB-Bench). Por isso este módulo também desconfia da entrada:
conceito fora da escala é trazido para dentro dela, com warning, antes de
entrar na conta.

Só conta o quesito `AVALIADO` com conceito. `nao_aplica`, `nao_avaliavel` e
`falhou` saem do numerador E do denominador — tirar só do numerador seria
descontar do candidato um item que ninguém avaliou.
"""

from __future__ import annotations

from collections.abc import Iterable

from loguru import logger

from .models import AvaliacaoQuesito, NotaCorrecao, OrigemQuesito, SituacaoQuesito

CASAS_DECIMAIS = 2

AVISO_NOTA_PARCIAL = (
    "Nota parcial: {falhas} de {total} quesitos de conteúdo não puderam ser avaliados "
    "e ficaram fora do cálculo — a nota reflete só a parte corrigida."
)


def _fracao(av: AvaliacaoQuesito) -> float | None:
    """
    Conceito normalizado em [0, 1], ou None se o quesito não puder entrar na conta.

    Conceito fora de [0, conceito_maximo] é corrigido para a borda mais próxima:
    o grader já valida contra a rubrica, mas esta é a última barreira antes de a
    nota chegar ao aluno.
    """
    conceito = av.conceito
    if conceito is None:
        return None
    if av.conceito_maximo <= 0:
        logger.warning(f"⚠️ {av.id}: conceito_maximo={av.conceito_maximo}; quesito fora da nota")
        return None
    if not 0 <= conceito <= av.conceito_maximo:
        ajustado = min(max(conceito, 0), av.conceito_maximo)
        logger.warning(
            f"⚠️ {av.id}: conceito {conceito} fora de [0, {av.conceito_maximo}]; "
            f"ajustado para {ajustado}"
        )
        conceito = ajustado
    return conceito / av.conceito_maximo


def _peso(av: AvaliacaoQuesito) -> float | None:
    """Peso > 0, ou None. Peso zero ou negativo distorceria a média em silêncio."""
    if av.peso <= 0:
        logger.warning(f"⚠️ {av.id}: peso {av.peso} inválido; quesito fora da nota")
        return None
    return av.peso


def _media_ponderada(
    avaliacoes: Iterable[AvaliacaoQuesito], nota_maxima: float
) -> tuple[float | None, int]:
    """(nota na escala de `nota_maxima`, quesitos que entraram), ou (None, 0)."""
    numerador = 0.0
    denominador = 0.0
    considerados = 0
    for av in avaliacoes:
        if not av.conta_na_nota:
            continue
        fracao, peso = _fracao(av), _peso(av)
        if fracao is None or peso is None:
            continue
        numerador += fracao * peso
        denominador += peso
        considerados += 1
    if denominador <= 0:
        return None, 0
    # min(): guarda contra arredondamento de ponto flutuante passar do teto.
    return min(numerador / denominador * nota_maxima, nota_maxima), considerados


def calcular_nota(
    avaliacoes: list[AvaliacaoQuesito], nota_maxima: float = 10.0
) -> NotaCorrecao | None:
    """
    Nota final, de conteúdo (específicos) e de forma (fixos), na mesma escala.

    Devolve None quando nenhum quesito pôde ser avaliado — "0,00" diria que o
    candidato errou tudo, quando o que houve foi falha da correção.
    """
    if nota_maxima <= 0:
        raise ValueError(f"nota_maxima deve ser positiva, recebido {nota_maxima}")

    nota, considerados = _media_ponderada(avaliacoes, nota_maxima)
    if nota is None:
        logger.warning(f"⚠️ Nenhum dos {len(avaliacoes)} quesitos entrou na nota")
        return None

    conteudo, _ = _media_ponderada(
        (a for a in avaliacoes if a.origem == OrigemQuesito.ESPECIFICO), nota_maxima
    )
    forma, _ = _media_ponderada(
        (a for a in avaliacoes if a.origem == OrigemQuesito.FIXO), nota_maxima
    )

    extras: dict[str, str] = {}
    especificos = [a for a in avaliacoes if a.origem == OrigemQuesito.ESPECIFICO]
    falhas = sum(a.situacao == SituacaoQuesito.FALHOU for a in especificos)
    if especificos and falhas * 2 > len(especificos):
        logger.warning(f"⚠️ {falhas}/{len(especificos)} quesitos específicos falharam: nota parcial")
        aviso = AVISO_NOTA_PARCIAL.format(falhas=falhas, total=len(especificos))
        extras["observacao"] = f"{NotaCorrecao.model_fields['observacao'].default} {aviso}"

    nota_final = round(nota, CASAS_DECIMAIS)
    return NotaCorrecao(
        nota_final=nota_final,
        nota_maxima=nota_maxima,
        percentual=round(nota / nota_maxima * 100, CASAS_DECIMAIS),
        nota_conteudo=round(conteudo, CASAS_DECIMAIS) if conteudo is not None else None,
        nota_forma=round(forma, CASAS_DECIMAIS) if forma is not None else None,
        quesitos_considerados=considerados,
        quesitos_excluidos=len(avaliacoes) - considerados,
        **extras,
    )
