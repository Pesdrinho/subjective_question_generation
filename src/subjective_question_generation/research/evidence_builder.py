"""
Montagem do `EvidenceBundle`.

O bundle reúne, antes da geração, todo o material confiável recuperado: trechos
do corpus, julgados e normas oficiais. Nenhum item é eleito principal e não há
ordem de autoridade — todos entram no material da geração com o mesmo peso. O
bundle é congelado: a geração deriva dele em vez de buscar livremente.
"""

from __future__ import annotations

import uuid
from typing import Any

from ..models.evidence import EvidenceBundle, EvidenceItem
from ..utils.document_classifier import identificador_fonte
from .source_verifier import MINIMO_PALAVRAS_CONTEUDO, verificar_lote


class EvidenceBuilderError(RuntimeError):
    """Não foi possível montar um bundle utilizável."""


def chunk_para_evidencia(
    resultado: dict[str, Any],
    discipline: str | None = None,
) -> EvidenceItem:
    """
    Converte um chunk do corpus vetorial em `EvidenceItem`.

    Nasce `secondary` + `retrieved`: o chunk tem texto, mas não tem URL oficial
    nem hash de origem que permita conferir que corresponde ao documento
    original. Chamar isso de fonte primária seria exatamente a promoção que o
    plano proíbe.
    """
    # O estado guarda `ReferenciaRAG.model_dump()` (conteudo_recuperado,
    # metadados, score_similaridade); a busca vetorial crua usa content,
    # metadata e similarity. Aceita os dois formatos — lendo só o segundo, os
    # trechos chegavam vazios e colapsavam num item "documento_desconhecido".
    metadata = dict(resultado.get("metadata") or resultado.get("metadados") or {})
    if not any(metadata.get(c) for c in ("referencia", "titulo_caso", "document_name")):
        if resultado.get("documento_nome"):
            metadata.setdefault("document_name", resultado["documento_nome"])
    conteudo = resultado.get("content") or resultado.get("conteudo_recuperado") or ""
    similaridade = resultado.get("similarity", resultado.get("score_similaridade"))
    identificador = identificador_fonte(metadata)

    return EvidenceItem(
        evidence_id=f"CORPUS:{identificador}",
        source_type="corpus_chunk",
        authority_level="secondary",
        verification_status="retrieved" if conteudo.strip() else "discovered",
        title=identificador,
        full_text=conteudo,
        discipline=discipline or metadata.get("disciplina") or metadata.get("area"),
        metadata={
            **metadata,
            "similarity": similaridade,
            "fonte": "corpus_vetorial",
        },
    )


def construir_bundle(
    itens: list[EvidenceItem],
    *,
    discipline: str,
    research_query: str = "",
    research_model: str = "",
    bundle_id: str | None = None,
    verificar: bool = True,
) -> EvidenceBundle:
    """
    Monta e congela o bundle a partir dos itens recuperados.

    Raises:
        EvidenceBuilderError: nenhum item com texto sobreviveu à verificação.
    """
    if not itens:
        raise EvidenceBuilderError("nenhuma evidência recuperada para montar o bundle")

    if verificar:
        aprovados, rejeitados = verificar_lote(itens)
    else:
        aprovados, rejeitados = list(itens), []

    if not aprovados:
        raise EvidenceBuilderError(
            f"todos os {len(itens)} itens recuperados foram rejeitados na verificação"
        )

    # Deduplicar por evidence_id, mantendo o de maior lastro.
    por_id: dict[str, EvidenceItem] = {}
    for item in aprovados:
        atual = por_id.get(item.evidence_id)
        if atual is None or item.palavras > atual.palavras:
            por_id[item.evidence_id] = item

    # Metadado processual descreve o processo, não o julgado: não é material.
    unicos = [
        i for i in por_id.values() if i.full_text.strip() and i.source_type != "process_metadata"
    ]
    if not unicos:
        raise EvidenceBuilderError("nenhum item recuperado tem texto utilizável")

    return EvidenceBundle(
        bundle_id=bundle_id or f"bundle-{uuid.uuid4().hex[:12]}",
        discipline=discipline,
        research_query=research_query,
        items=unicos,
        rejected_items=rejeitados,
        research_model=research_model,
    )


# Lastro mínimo por modalidade, em palavras.
#
# O serviço oral tem uma forma de questão só e usava
# `MINIMO_PALAVRAS_CONTEUDO` (100) também aqui. Aqui não serve: o padrão de
# resposta de uma peça processual é muito mais longo que o de uma dissertativa,
# e o mesmo bundle que sustenta uma é fino demais para a outra.
#
# ⚠️ Estes números NÃO podem virar `MINIMO_PALAVRAS_CONTEUDO`. Aquela constante
# governa outra decisão — se um ITEM tem texto bastante para valer como
# fundamento (`content_verified`, em `source_verifier`). Subi-la para 800
# rebaixaria todo item legítimo e contradiria a escada de verificação do
# doc 07 §6. São dois juízos distintos que por acaso se medem na mesma unidade.
LASTRO_MINIMO_POR_MODALIDADE: dict[str, int] = {
    "padrao": 400,
    "parecer": 600,
    "peca": 800,
}

LASTRO_MINIMO_PADRAO = 400


def lastro_minimo(tipo_questao: str | None) -> int:
    """Piso de lastro da modalidade, caindo no de `padrao` quando desconhecida."""
    chave = getattr(tipo_questao, "value", tipo_questao) or ""
    return LASTRO_MINIMO_POR_MODALIDADE.get(str(chave), LASTRO_MINIMO_PADRAO)


def bundle_tem_lastro_suficiente(
    bundle: EvidenceBundle, *, minimo: int = MINIMO_PALAVRAS_CONTEUDO
) -> tuple[bool, str]:
    """
    O bundle sustenta um padrão de resposta desta modalidade?

    Checagem separada dos invariantes porque é juízo de **suficiência**, não de
    validade: um bundle pode ser perfeitamente válido e ainda assim fino demais.

    Bundle magro **não é erro** — a geração segue. Mas quem consome (o gate, o
    log, o JSON final) precisa saber, porque é ele que explica um padrão de
    resposta que completou a lacuna de memória.
    """
    palavras = bundle.palavras_totais
    if palavras < minimo:
        return False, (
            f"apenas {palavras} palavras de lastro no bundle "
            f"(mínimo {minimo}); o gerador precisaria completar "
            "a partir de conhecimento pré-treinado"
        )
    return True, f"{palavras} palavras de lastro em {len(bundle.items)} item(ns)"
