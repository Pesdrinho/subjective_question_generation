"""
Etapa: preparar e congelar o contexto de geração.

Roda **antes** de `gerar_texto_apoio`, porque a questão deve derivar do material
recuperado. Se rodasse depois, o material serviria no máximo para conferir o que
o modelo já tinha inventado.

O contrato é:

    prepare → readiness → freeze → generate → validate

Toda I/O termina aqui. Os nós de texto, perguntas, resposta e quesitos só
consomem o snapshot; nenhum deles volta à rede nem troca o material.

## Por que o bundle NÃO viaja no estado

Cada nó do grafo termina em `create_state_update`, que serializa o estado
inteiro com `model_dump()`, e o LangGraph o revalida antes do nó seguinte. Um
`EvidenceBundle` completo tem 50–250 KB de inteiro teor; ele seria serializado
e revalidado **dez vezes**, e gravado em disco outras dez pelo `track_state` —
que escreve num volume de logs, não num cofre.

O doc 07 §1 já prescreve a saída: *"a geração recebe apenas `context_id`"*. O
bundle é persistido **uma vez** no cache de pesquisa, chaveado pelo hash, e o
estado carrega só o que os prompts precisam ler.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from loguru import logger

from ...models.evidence import EvidenceBundle
from ...models.schemas import FlowState, TipoQuestao
from ...research.evidence_builder import (
    EvidenceBuilderError,
    bundle_tem_lastro_suficiente,
    lastro_minimo,
)
from ...research.material import SEM_MATERIAL, renderizar_material
from ...research.orchestrator import ResearchOrchestrator

# Recorte de busca por tipo de peça.
#
# O oral tem uma modalidade só. Aqui o que sustenta uma peça **não é o mérito**:
# é o cabimento e o rito. Uma apelação se decide por efeito suspensivo e
# dialeticidade, não pela tese de fundo — e buscar pelo mérito traz acórdão que
# não sustenta a peça pedida.
TERMOS_POR_PECA: dict[str, str] = {
    "peticao_inicial": "requisitos petição inicial tutela provisória",
    "contestacao": "contestação preliminares prejudiciais",
    "apelacao": "apelação efeito suspensivo dialeticidade",
    "agravo_instrumento": "agravo de instrumento cabimento rol taxativo",
    "recurso_especial": "recurso especial prequestionamento súmula 7",
    "recurso_extraordinario": "repercussão geral recurso extraordinário",
}


# Formato aceito para a consulta formulada. Um modelo que devolve um parágrafo
# não formulou uma consulta — e mandar o parágrafo para uma busca conjuntiva
# devolve zero resultados.
MIN_PALAVRAS_CONSULTA = 3
MAX_PALAVRAS_CONSULTA = 14

# Como descrever a modalidade ao formulador. O recorte útil muda: para peça é
# processual, para parecer é material.
_DESCRICAO_MODALIDADE = {
    "padrao": "questão dissertativa de segunda fase",
    "parecer": "parecer jurídico",
    "peca": "peça processual",
}


async def formular_consulta_jurisprudencia(state: FlowState) -> str:
    """
    Pede ao modelo os termos de busca.

    Divisão deliberada de responsabilidade: **o modelo formula a consulta**,
    porque conhece o recorte temático e produz termos melhores que o nome cru
    da disciplina — que casa com quase todo acórdão do acervo. Mas **quem
    decide buscar é o fluxo**: deixar essa decisão ao modelo foi o que produziu,
    no serviço oral, execuções sem nenhuma consulta a fonte oficial.

    Falha aqui não interrompe: cai para a disciplina, que é a consulta que o
    pipeline já usava.
    """
    modalidade = _DESCRICAO_MODALIDADE.get(
        getattr(state.tipo_questao, "value", str(state.tipo_questao)), "questão"
    )
    if state.tipo_questao == TipoQuestao.PECA and state.tipo_peca:
        subtipo = getattr(state.tipo_peca, "value", str(state.tipo_peca)).replace("_", " ")
        modalidade = f"{modalidade} do tipo {subtipo}"

    instrucao = (
        f"Você prepara a busca de jurisprudência para uma {modalidade} de concurso "
        f"público na disciplina: {state.disciplina}.\n\n"
        "Escreva UMA consulta de busca para um acervo de acórdãos brasileiros.\n"
        "Regras:\n"
        "- 3 a 7 palavras, na linguagem do acórdão (termos do instituto jurídico);\n"
        "- escolha um ponto controvertido concreto e atual da disciplina;\n"
        "- sem nomes de tribunal, sem datas, sem operadores, sem aspas;\n"
        "- responda APENAS com a consulta, sem explicação.\n\n"
        "Consulta:"
    )

    try:
        from ...utils.llms import gemini_flash
        from ...utils.uso_tokens import invocar_com_medicao

        resposta = invocar_com_medicao(gemini_flash, instrucao, "formular_consulta")
        consulta = " ".join(str(resposta.content).strip().splitlines()[0].split())
        consulta = consulta.strip().strip('"').strip("'").strip(".")

        if MIN_PALAVRAS_CONSULTA <= len(consulta.split()) <= MAX_PALAVRAS_CONSULTA:
            logger.info(f"🧠 Consulta de jurisprudência formulada: '{consulta}'")
            return consulta

        logger.warning(f"⚠️ Consulta descartada (fora do formato): '{consulta[:80]}'")
    except Exception as e:
        logger.warning(f"⚠️ Não foi possível formular consulta: {e}")

    return state.disciplina


def _pipeline_ligado() -> bool:
    return os.getenv("USE_EVIDENCE_PIPELINE", "true").strip().lower() != "false"


def _diretorio_cache() -> Path:
    return Path(os.getenv("RESEARCH_CACHE_DIR", ".cache/research"))


def montar_consulta_de_pesquisa(state: FlowState) -> str:
    """
    A consulta enviada às fontes, ajustada à modalidade.

    Para `peca`, acrescenta o vocabulário processual do subtipo: o que sustenta
    uma peça é o cabimento e o rito, não o mérito.
    """
    base = f"{state.disciplina} {state.consulta_jurisprudencia or ''}".strip()

    if state.tipo_questao == TipoQuestao.PECA and state.tipo_peca:
        chave = getattr(state.tipo_peca, "value", str(state.tipo_peca))
        termos = TERMOS_POR_PECA.get(chave)
        if termos:
            return f"{base} {termos}".strip()

    return base


def _persistir_bundle(bundle: EvidenceBundle, context_hash: str) -> str | None:
    """
    Grava o bundle uma vez, fora do estado.

    Falhar aqui não pode derrubar a geração: o snapshot é para auditoria, e a
    material já foi renderizado.
    """
    try:
        destino = _diretorio_cache() / "contextos"
        destino.mkdir(parents=True, exist_ok=True)
        caminho = destino / f"{context_hash[:16]}.json"
        caminho.write_text(
            json.dumps(bundle.model_dump(mode="json"), ensure_ascii=False),
            encoding="utf-8",
        )
        return str(caminho)
    except OSError as e:
        logger.warning(f"⚠️ Não foi possível persistir o bundle: {e}")
        return None


def _hash_do_bundle(bundle: EvidenceBundle) -> str:
    """Hash estável do material inteiro (não de um item só)."""
    assinatura = "|".join(sorted(f"{i.evidence_id}:{i.sha256}" for i in bundle.items))
    return hashlib.sha256(assinatura.encode("utf-8")).hexdigest()


def _avaliar_readiness(
    bundle: EvidenceBundle | None,
    *,
    lastro_ok: bool,
    tem_rag: bool,
) -> tuple[bool, dict[str, bool], list[str]]:
    """
    Readiness mínimo do doc 03 §4.

    Calculado desde já, **mas ainda não usado como gate** — ver a nota no fim
    deste módulo.
    """
    julgados = [i for i in (bundle.items if bundle else []) if i.e_julgado]

    checks = {
        "rag_filtered_by_discipline": tem_rag,
        "evidence_bundle_created": bundle is not None,
        "material_has_content": bool(bundle and bundle.itens_com_texto),
        "judgments_coherent_or_absent": all(
            (j.metadata or {}).get("subject_coherence", {}).get("coherent", True)
            for j in julgados
        ),
        "sufficient_evidence": lastro_ok,
    }
    motivos = [f"falhou: {nome}" for nome, ok in checks.items() if not ok]
    return all(checks.values()), checks, motivos


async def preparar_contexto_geracao(state: FlowState, log_results: bool = True) -> None:
    """
    Pesquisa as fontes oficiais, monta o bundle e congela o contexto.

    Nunca levanta: falha de pesquisa **não interrompe** a geração — ela segue
    pelo caminho da busca vetorial. O que não pode acontecer é a falha virar
    silêncio, e por isso ela fica registrada em `fontes_com_falha` e o material
    vira instrução explícita de escopo.
    """
    if log_results:
        logger.info("🔄 ETAPA: Preparar Contexto de Geração")

    if not _pipeline_ligado():
        logger.info("⏭️ USE_EVIDENCE_PIPELINE=false — pesquisa em fontes oficiais desligada")
        state.material_pesquisado = SEM_MATERIAL
        return

    inicio = time.time()

    # A consulta é formulada ANTES da busca, e guardada no estado: é ela que
    # aparece no `research_query` do bundle e no relatório de auditoria.
    if not state.consulta_jurisprudencia:
        state.consulta_jurisprudencia = await formular_consulta_jurisprudencia(state)

    consulta = montar_consulta_de_pesquisa(state)

    try:
        async with ResearchOrchestrator() as orquestrador:
            bundle, relatorio = await orquestrador.montar_bundle(
                consulta,
                discipline=state.disciplina,
                chunks_corpus=state.referencias_rag or [],
                consulta_jurisprudencia=state.consulta_jurisprudencia or "",
                research_model="corpus+stj+jurisprudencias.ai+exordial+senado",
            )
    except EvidenceBuilderError as e:
        # Nenhuma fonte produziu material utilizável. É fato apurado, com o
        # detalhe de cada fonte — não um bundle vazio que o prompt trataria
        # como "nada relevante encontrado".
        logger.warning(f"⚠️ Nenhum material oficial recuperado: {e}")
        state.fontes_com_falha["pesquisa_oficial"] = str(e)
        state.material_pesquisado = SEM_MATERIAL
        return
    except Exception as e:
        logger.warning(f"⚠️ Pesquisa em fontes oficiais falhou: {e}")
        state.fontes_com_falha["pesquisa_oficial"] = f"{type(e).__name__}: {e}"
        state.material_pesquisado = SEM_MATERIAL
        return

    minimo = lastro_minimo(state.tipo_questao)
    lastro_ok, motivo_lastro = bundle_tem_lastro_suficiente(bundle, minimo=minimo)

    pronto, checks, motivos = _avaliar_readiness(
        bundle, lastro_ok=lastro_ok, tem_rag=bool(state.referencias_rag)
    )

    # ---- congelamento -----------------------------------------------------
    state.material_pesquisado = renderizar_material(bundle)
    state.generation_context_id = bundle.bundle_id
    state.generation_context_hash = _hash_do_bundle(bundle)
    state.context_ready = pronto
    state.fontes_com_falha.update(relatorio.fontes_com_falha)

    # Resumo enxuto — identificação verificável, sem inteiro teor. O texto
    # completo vive no arquivo persistido, não no estado.
    state.resumo_evidencia = {
        "bundle_id": bundle.bundle_id,
        "consulta": consulta,
        "itens": len(bundle.items),
        "palavras_totais": bundle.palavras_totais,
        "rejeitados": len(bundle.rejected_items),
        "lastro_suficiente": lastro_ok,
        "lastro_minimo_da_modalidade": minimo,
        "lastro_motivo": motivo_lastro,
        # Todas as fontes do material, sem item principal.
        "fontes": [
            {
                "id": item.evidence_id,
                "titulo": item.title,
                "tipo": item.source_type,
                "tribunal": item.tribunal,
                "url": item.official_url,
                "verificacao": item.verification_status,
                "palavras": item.palavras,
            }
            for item in bundle.items
        ],
        "readiness": {"ready": pronto, "checks": checks, "motivos": motivos},
        "arquivo": _persistir_bundle(bundle, state.generation_context_hash),
        "duracao_segundos": round(time.time() - inicio, 2),
    }

    if log_results:
        logger.info(bundle.resumo_auditoria())
        logger.info(f"   lastro: {motivo_lastro} (mínimo da modalidade: {minimo})")
        if not pronto:
            # ⚠️ Modo observação: `context_ready` é calculado e REGISTRADO, mas
            # ainda não bloqueia. Primeiro se mede a taxa real sobre execuções
            # reais; depois se decide barrar. Ligar o gate no primeiro dia, sem
            # série histórica, reprova em massa por erro de apuração — e ensina
            # a equipe a desligá-lo.
            logger.warning(f"   ⚠️ contexto NÃO pronto ({', '.join(motivos)}) — seguindo assim mesmo")
