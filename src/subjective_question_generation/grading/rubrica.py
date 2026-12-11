"""
Rubrica da correção: converte os quesitos da questão gerada em `QuesitoRubrica`.

A questão gerada (`QuestaoJuridica`) carrega duas famílias de quesitos no
formato plano `conceito_0..conceito_4`:

- **fixos** — a rubrica formal da modalidade, vinda dos
  `question_config/**/quesitos_fixos.yaml`. Em parecer e peça são binários: os
  conceitos 2–4 chegam como string vazia, e é isso que os denuncia;
- **específicos** — gerados com a questão, sempre 0–4. Os descritores costumam
  ser genéricos e idênticos entre quesitos: o conteúdo está no NOME do quesito.

O que este módulo decide, por código e não por prompt:

1. **Escala real de cada quesito.** Só entram os descritores com texto; o
   conceito máximo é a maior chave que sobrou. Pedir ao corretor um conceito 3
   num quesito binário produz número que a aritmética não sabe interpretar.
2. **O que não se avalia em texto digitado.** Margem é propriedade da folha
   manuscrita; num texto colado ou extraído de PDF ela não existe. O quesito
   continua visível no resultado, mas como `nao_avaliavel`, fora da nota.
3. **Peso.** Vem de `question_config/pesos_correcao.yaml`, por modalidade e
   origem — o YAML documenta a conta que leva aos números.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any

from loguru import logger

from ..models.schemas import QuesitoPergunta, QuestaoJuridica
from ..utils.yaml_loader import load_yaml
from .models import OrigemQuesito, QuesitoRubrica

CAMINHO_PESOS = Path(__file__).resolve().parent.parent / "question_config" / "pesos_correcao.yaml"

# Peso usado quando o YAML falta, não traz a modalidade ou traz valor inválido.
# 1,0 para tudo é a média simples: a correção continua, só perde a ponderação.
PESO_PADRAO = 1.0

# Termos (já normalizados) que marcam um quesito FIXO como não avaliável em
# texto digitado. Comparados por TOKEN do nome normalizado, não por substring.
#
# Vale só para os fixos: eles vêm do YAML e "Respeito às Margens" é, de fato, sobre
# a folha. Um específico nasce do conteúdo jurídico — "Margem de Preferência na
# Licitação" (Lei 14.133/2021) é tese, e marcá-lo como não avaliável tiraria
# conteúdo da nota.
PADROES_NAO_AVALIAVEIS_EM_TEXTO: tuple[str, ...] = ("margem", "margens")

_CONCEITOS = range(5)


# --------------------------------------------------------------------------- #
#                              Normalização de nome                            #
# --------------------------------------------------------------------------- #


def normalizar_nome(nome: str) -> str:
    """
    "Fundamentação Jurídica" → "fundamentacao_juridica".

    O nome do quesito fixo chega transformado por `.replace('_', ' ').title()` no
    loader e o do específico vem livre do LLM; casar override de peso e padrão
    de margem exige uma forma única, imune a acento, caixa e pontuação.
    """
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFKD", nome.casefold()) if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9]+", "_", sem_acento).strip("_")


def _valor(campo: Any) -> str:
    """Enum ou string → string (`QuestaoJuridica` usa `use_enum_values`, mas nem sempre)."""
    return str(getattr(campo, "value", campo))


# --------------------------------------------------------------------------- #
#                                     Pesos                                    #
# --------------------------------------------------------------------------- #


@lru_cache(maxsize=8)
def carregar_pesos(caminho: Path | str | None = None) -> dict[str, dict[str, Any]]:
    """
    Lê `pesos_correcao.yaml` e devolve o bloco `modalidades`.

    Em cache porque a rubrica é montada a cada correção e o arquivo só muda com
    deploy. Arquivo ausente ou malformado não derruba a correção: devolve `{}` e
    todo peso vira `PESO_PADRAO` — com warning, para não passar despercebido.

    As chaves de `overrides_fixos` são normalizadas aqui, para que quem edita o
    YAML possa escrever "Do Direito" ou "do_direito" indistintamente.

    Não mute o dicionário devolvido: ele é compartilhado pelo cache.
    """
    alvo = Path(caminho) if caminho is not None else CAMINHO_PESOS
    try:
        dados = load_yaml(str(alvo)) or {}
    except (FileNotFoundError, ValueError) as e:
        logger.warning(
            f"⚠️ Pesos da correção indisponíveis ({e}); usando peso {PESO_PADRAO} para todos"
        )
        return {}

    modalidades = dados.get("modalidades") if isinstance(dados, dict) else None
    if not isinstance(modalidades, dict):
        logger.warning(f"⚠️ {alvo} sem bloco 'modalidades'; usando peso {PESO_PADRAO} para todos")
        return {}

    normalizado: dict[str, dict[str, Any]] = {}
    for modalidade, config in modalidades.items():
        if not isinstance(config, dict):
            logger.warning(f"⚠️ Pesos de '{modalidade}' não são um mapa; ignorados")
            continue
        overrides = config.get("overrides_fixos") or {}
        normalizado[str(modalidade)] = {
            **config,
            "overrides_fixos": {normalizar_nome(str(k)): v for k, v in overrides.items()},
        }
    return normalizado


def _peso_valido(valor: Any, contexto: str) -> float:
    """Peso tem de ser número finito > 0; qualquer outra coisa vira `PESO_PADRAO`."""
    if (
        isinstance(valor, bool)
        or not isinstance(valor, int | float)
        or not math.isfinite(valor)
        or valor <= 0
    ):
        logger.warning(f"⚠️ Peso inválido para {contexto}: {valor!r}; usando {PESO_PADRAO}")
        return PESO_PADRAO
    return float(valor)


def peso_quesito(
    tipo_questao: str,
    origem: OrigemQuesito,
    nome: str,
    pesos: Mapping[str, Mapping[str, Any]] | None = None,
) -> float:
    """
    Peso de um quesito: override por nome (só fixos) → peso da origem → 1,0.

    O override é restrito aos fixos porque o nome do específico é livre: um
    específico chamado "Do Direito" não pode herdar o peso do fixo homônimo.
    """
    modalidades = carregar_pesos() if pesos is None else pesos
    config = modalidades.get(tipo_questao)
    if not config:
        # Com o YAML ausente o warning já saiu no carregamento; aqui só avisa
        # quando o arquivo existe e esqueceu a modalidade.
        if modalidades:
            logger.warning(f"⚠️ Modalidade '{tipo_questao}' sem pesos no YAML; usando {PESO_PADRAO}")
        return PESO_PADRAO

    if origem == OrigemQuesito.FIXO:
        overrides = config.get("overrides_fixos") or {}
        chave = normalizar_nome(nome)
        if chave in overrides:
            return _peso_valido(overrides[chave], f"{tipo_questao}/{chave}")
        return _peso_valido(config.get("fixo"), f"{tipo_questao}/fixo")
    return _peso_valido(config.get("especifico"), f"{tipo_questao}/especifico")


# --------------------------------------------------------------------------- #
#                                    Rubrica                                   #
# --------------------------------------------------------------------------- #


def _avaliavel_em_texto(nome: str, origem: OrigemQuesito) -> bool:
    if origem != OrigemQuesito.FIXO:
        return True
    tokens = set(normalizar_nome(nome).split("_"))
    return not tokens.intersection(PADROES_NAO_AVALIAVEIS_EM_TEXTO)


def _converter(
    quesito: QuesitoPergunta,
    id_quesito: str,
    origem: OrigemQuesito,
    tipo_questao: str,
    pesos: Mapping[str, Mapping[str, Any]],
) -> QuesitoRubrica | None:
    descritores = {
        i: texto.strip()
        for i in _CONCEITOS
        if isinstance(texto := getattr(quesito, f"conceito_{i}", None), str) and texto.strip()
    }
    if not descritores:
        logger.warning(f"⚠️ {id_quesito} '{quesito.nome}' sem descritor utilizável; descartado")
        return None

    conceito_maximo = max(descritores)
    if conceito_maximo < 1:
        # Só o conceito 0: não há como acertar o quesito, e conceito/0 não é nota.
        logger.warning(f"⚠️ {id_quesito} '{quesito.nome}' só tem conceito 0; descartado")
        return None

    nao_aplica = (quesito.nao_aplica or "").strip() or None
    return QuesitoRubrica(
        id=id_quesito,
        nome=quesito.nome,
        origem=origem,
        descritores=descritores,
        nao_aplica=nao_aplica,
        conceito_maximo=conceito_maximo,
        peso=peso_quesito(tipo_questao, origem, quesito.nome, pesos),
        avaliavel_em_texto=_avaliavel_em_texto(quesito.nome, origem),
    )


def montar_rubrica(
    questao: QuestaoJuridica,
    *,
    pesos: Mapping[str, Mapping[str, Any]] | None = None,
) -> list[QuesitoRubrica]:
    """
    Fixos (`F01`, `F02`, ...) seguidos de específicos (`E01`, ...).

    O número do id é a POSIÇÃO do quesito na lista de origem, não a posição
    entre os que sobreviveram: se `F02` for descartado, o terceiro fixo continua
    `F03`. Assim o id aponta sempre para o mesmo quesito da questão salva, e um
    descarte não renumera os apontamentos dos demais.

    `pesos` existe para teste; em produção vem de `carregar_pesos()`.
    """
    tipo = _valor(questao.tipo_questao)
    modalidades = carregar_pesos() if pesos is None else pesos

    rubrica: list[QuesitoRubrica] = []
    for prefixo, origem, quesitos in (
        ("F", OrigemQuesito.FIXO, questao.quesitos_fixos),
        ("E", OrigemQuesito.ESPECIFICO, questao.quesitos_especificos),
    ):
        for posicao, quesito in enumerate(quesitos, start=1):
            convertido = _converter(quesito, f"{prefixo}{posicao:02d}", origem, tipo, modalidades)
            if convertido is not None:
                rubrica.append(convertido)

    nao_avaliaveis = sum(not q.avaliavel_em_texto for q in rubrica)
    logger.info(
        f"📐 Rubrica {questao.id_questao}: "
        f"{sum(q.origem == OrigemQuesito.FIXO for q in rubrica)} fixos + "
        f"{sum(q.origem == OrigemQuesito.ESPECIFICO for q in rubrica)} específicos"
        f"{f' ({nao_avaliaveis} não avaliáveis em texto)' if nao_avaliaveis else ''}"
    )
    if not rubrica:
        logger.warning(f"⚠️ Questão {questao.id_questao} sem nenhum quesito utilizável")
    return rubrica
