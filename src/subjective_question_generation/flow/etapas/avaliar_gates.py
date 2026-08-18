"""
Etapa: avaliar os gates de qualidade, em modo observação.

Roda entre `gerar_quesitos` e `formatar_questao`, e é o nó que **liga os
validadores da F5 ao fluxo**.

## Por que existe um nó só para isto

`citation_validator` e `document_scope_validator` foram portados, adaptados por
modalidade e cobertos por teste na F5 — e não eram chamados por nó nenhum. As
duas linhas correspondentes do painel de métricas ("citações sem lastro" e
"issues bloqueantes de escopo") ficavam *não medido* não por falta de métrica,
mas por falta da chamada: o harness já sabia ler
`evidencias_auditoria.citacoes.sem_lastro` desde a F0.5.

É o mesmo defeito que a F6 corrigiu do outro lado — *guardar a evidência no
estado não é integrá-la*, agora na forma *portar o validador não é ligá-lo*.

## Posição no grafo

Depois de `gerar_quesitos`, porque o validador de escopo varre também os
quesitos; antes de `formatar_questao`, porque é lá que o bloco de auditoria é
projetado na saída. `formatar_questao` continua puramente formatador.

## Modo observação

Nenhum gate interrompe a geração, e nenhum devolve `bloqueante=True` enquanto
`MODO_OBSERVACAO` valer. Os dados já sugerem a política: zero dispositivos
revogados em três lotes de dez. Ver validation/gates.py.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

from ...models.evidence import EvidenceItem
from ...models.rag_references import ReferenciaRAG, ReferenciasRAGCollection
from ...models.schemas import FlowState
from ...research.formatters import SEM_ANCORA_OFICIAL
from ...utils.citation_validator import validar_citacoes
from ...utils.document_scope_validator import validar_escopo_documental
from ...validation.gates import (
    gate_citacao_sem_lastro,
    gate_escopo_documental,
    gate_lastro_do_bundle,
    gate_norma_revogada,
)


def _pipeline_ligado() -> bool:
    return os.getenv("USE_EVIDENCE_PIPELINE", "true").strip().lower() != "false"


def _colecao_rag(state: FlowState) -> ReferenciasRAGCollection:
    """
    Reconstrói a coleção a partir dos dicts do estado.

    O estado guarda `model_dump()` das referências porque é o que sobrevive ao
    round-trip do LangGraph; os validadores trabalham com o modelo.
    """
    colecao = ReferenciasRAGCollection()
    for bruto in state.referencias_rag or []:
        try:
            colecao.referencias.append(ReferenciaRAG(**bruto))
        except Exception as e:  # referência malformada não pode custar o gate
            logger.warning(f"⚠️ Referência RAG ignorada na validação: {e}")
    colecao.total_documentos_recuperados = len(colecao.referencias)
    return colecao


def _itens_do_bundle(state: FlowState) -> tuple[list[EvidenceItem], bool]:
    """
    Recarrega os julgados do bundle congelado, do disco.

    O bundle **não viaja no estado** por decisão de arquitetura (50–250 KB de
    inteiro teor seriam serializados e gravados dez vezes num volume de logs).
    Ele é persistido uma vez em `RESEARCH_CACHE_DIR/contextos/`, e é de lá que
    esta etapa o lê — a única que precisa do texto completo.

    Devolve também se a leitura funcionou: sem os julgados, a citação do próprio
    acórdão que ancorou a questão apareceria como "sem lastro", e o número
    lançado no painel seria um falso positivo. Uma indisponibilidade que não
    aparece no relatório vira defeito medido.
    """
    resumo = state.resumo_evidencia or {}
    caminho = resumo.get("arquivo")
    if not caminho:
        return [], False

    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
        itens = [EvidenceItem(**bruto) for bruto in dados.get("items", [])]
        return itens, True
    except (OSError, ValueError, TypeError) as e:
        logger.warning(f"⚠️ Bundle congelado não pôde ser relido ({caminho}): {e}")
        return [], False


def _titulo_da_ancora(state: FlowState) -> str | None:
    return ((state.resumo_evidencia or {}).get("ancora") or {}).get("titulo") or None


@dataclass(frozen=True)
class AncoraRenderizada:
    """
    O material que o gerador de fato leu, como via de lastro.

    Duck typing dos atributos que os dois validadores consultam por `getattr`.
    **Não** é um `EvidenceItem`, e não deve fingir ser: aquele modelo tem
    invariantes que descrevem um item recuperado de uma fonte (autoridade
    `official_primary` exige URL oficial), e isto é o render de um bundle
    inteiro para o prompt.

    Existe porque `material_ancora` é a definição mais estreita e mais honesta
    de "material recuperado": é literalmente o texto que os quatro prompts
    receberam. O bundle em disco pode conter item que nunca chegou ao prompt, e
    o disco pode não estar disponível — foi o que aconteceu na primeira
    verificação da F8, com `RESEARCH_CACHE_DIR` apontando para o caminho do
    container. Sem esta via, a citação tirada da própria âncora é marcada como
    invenção, que é o falso positivo mais caro que este gate pode produzir.
    """

    full_text: str
    title: str = ""
    tribunal: str | None = None
    process_number: str | None = None
    evidence_id: str = ""


def _ancora_como_lastro(state: FlowState) -> AncoraRenderizada | None:
    material = (state.material_ancora or "").strip()
    if not material:
        return None

    # `SEM_ANCORA_OFICIAL` é a INSTRUÇÃO que substitui a âncora quando nenhum
    # material foi recuperado — "não cite acórdão fora do material". Tratá-la
    # como lastro faria o gate lastrear citações no próprio aviso de que não há
    # lastro, e "art. 5" casaria com o texto do aviso.
    if material == SEM_ANCORA_OFICIAL.strip():
        return None

    ancora = (state.resumo_evidencia or {}).get("ancora") or {}
    return AncoraRenderizada(
        full_text=material,
        title=str(ancora.get("titulo") or ""),
        tribunal=ancora.get("tribunal"),
        evidence_id=str(ancora.get("id") or ""),
    )


def _bloco_citacoes(
    resultado,
    colecao_flags,
    *,
    bundle_relido: bool,
    ancora_como_lastro: bool,
) -> dict:
    """
    O bloco que o harness lê.

    ⚠️ `sem_lastro` é o nome que `harness_baseline._citacoes_sem_lastro`
    procura. Renomear aqui faz a métrica voltar a `None` — *não medido* — sem
    nenhum erro visível.
    """
    return {
        "total": resultado.total_citacoes,
        "verificadas": resultado.verificadas,
        "sem_lastro": resultado.nao_verificadas,
        "taxa_verificacao": round(resultado.taxa_verificacao, 3),
        "mistura_fontes": resultado.mistura_fontes,
        "fontes_jurisprudenciais_usadas": sorted(resultado.fontes_jurisprudenciais_usadas),
        # Quais vias de lastro estavam disponíveis. Sem isso, `sem_lastro` é um
        # número sem denominador: ele superestima a invenção exatamente quando
        # uma via falhou, e quem lê o painel não teria como saber.
        "vias_de_lastro": {
            "bundle_relido_do_disco": bundle_relido,
            "ancora_renderizada": ancora_como_lastro,
        },
        "nao_verificadas": [
            c.como_dict() for c in resultado.citacoes_nao_verificadas[:10]
        ],
        "inaceitabilidade": colecao_flags.resumo(),
    }


def _bloco_escopo(resultado) -> dict:
    """
    ⚠️ As chaves são em português (`severidade`), e não as de
    `ScopeIssue.as_dict()` (`severity`).

    `harness_baseline._issues_bloqueantes_escopo` conta
    `i.get("severidade") == "bloqueante"`. Emitir a chave em inglês devolveria
    zero em vez de `None`: **medido e deu zero** para uma questão que tem issue
    bloqueante — pior que não medir. Há teste travando os dois lados.
    """
    return {
        "is_valid": resultado.is_valid,
        "total_issues": resultado.total_issues,
        "tem_bloqueantes": resultado.has_blocking_issues,
        "issues": [
            {
                "secao": i.section,
                "rotulo": i.label,
                "evidencia": i.evidence,
                "severidade": i.severity,
                "motivo": i.reason,
            }
            for i in resultado.issues
        ],
    }


def avaliar_gates(state: FlowState, log_results: bool = True) -> None:
    """
    Roda os validadores e registra o veredicto de cada gate.

    Nunca levanta e nunca bloqueia: esta etapa é observação. Uma falha aqui não
    pode custar uma geração já paga — ela vira registro.
    """
    if log_results:
        logger.info("🔄 ETAPA: Avaliar Gates (modo observação)")

    if not _pipeline_ligado():
        logger.info("⏭️ USE_EVIDENCE_PIPELINE=false — gates desligados")
        return

    try:
        colecao_rag = _colecao_rag(state)

        # O lastro é a UNIÃO das vias (doc 04 §1, correção 3). Aqui são duas:
        # o bundle relido do disco, quando disponível, e a âncora renderizada,
        # que é o texto que os prompts de fato receberam. A segunda é a que
        # sobrevive quando o cache não está gravável.
        do_disco, bundle_relido = _itens_do_bundle(state)
        ancora = _ancora_como_lastro(state)
        julgados = [*do_disco, *([ancora] if ancora else [])]

        resultado_citacoes, flags = validar_citacoes(
            state.padrao_resposta or "",
            colecao_rag,
            documento_ancora_titulo=_titulo_da_ancora(state),
            legislacao_verificada=state.legislacao_consultada,
            jurisprudencia_verificada=julgados,
        )

        resultado_escopo = validar_escopo_documental(
            texto_apoio=state.texto_apoio or "",
            perguntas=state.perguntas or [],
            padrao_resposta=state.padrao_resposta or "",
            quesitos_especificos=state.quesitos_variaveis or [],
            referencias_rag=colecao_rag,
            jurisprudencia=julgados,
            legislacao=state.legislacao_consultada,
            tipo_questao=state.tipo_questao,
        )

        gates = [
            gate_norma_revogada(state.legislacao_consultada),
            gate_lastro_do_bundle(state.resumo_evidencia),
            gate_citacao_sem_lastro(resultado_citacoes),
            gate_escopo_documental(resultado_escopo),
        ]

        state.auditoria_validacao = {
            "modo": "observacao",
            "gates": [g.as_dict() for g in gates],
            "citacoes": _bloco_citacoes(
                resultado_citacoes,
                flags,
                bundle_relido=bundle_relido,
                ancora_como_lastro=ancora is not None,
            ),
            "escopo_documental": _bloco_escopo(resultado_escopo),
        }

        if log_results:
            _logar(gates)

    except Exception as e:
        # Observação que derruba geração paga não é observação.
        logger.warning(f"⚠️ Avaliação de gates falhou: {type(e).__name__}: {e}")
        state.auditoria_validacao = {
            "modo": "observacao",
            "erro": f"{type(e).__name__}: {e}",
            "gates": [],
        }


def _logar(gates) -> None:
    """
    Uma linha por gate, com os três estados distintos.

    `✓` apurou e passou, `✗` apurou e reprovou, `∅` não havia o que apurar.
    Colapsar o terceiro no primeiro é como um gate que aprova em silêncio
    quando não sabe passa por um gate que funciona.
    """
    logger.info("🚦 GATES (modo observação — nenhum bloqueia)")
    for gate in gates:
        if not gate.apurado:
            simbolo = "∅"
        elif gate.aprovado:
            simbolo = "✓"
        else:
            simbolo = "✗"
        logger.info(f" {simbolo} {gate.gate_id:<32} {gate.motivo}")
