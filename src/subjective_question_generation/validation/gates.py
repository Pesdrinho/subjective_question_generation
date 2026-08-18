"""
Gates de publicação, em modo observação.

Cada gate é uma **função pura** `(dado apurado) -> GateResult`, sem acesso a
estado, rede ou disco. Quem os chama é o nó `avaliar_gates`; assim o veredicto
pode ser testado sem montar um grafo, e o nó fica responsável só por reunir os
insumos.

## Três decisões herdadas do doc 04 §2

1. **Não bloqueante de propósito.** Primeiro se mede a taxa real sobre
   execuções reais, depois se decide barrar. Um gate que reprova no primeiro
   dia, sem série histórica, reprova em massa por erro de apuração — e ensina a
   equipe a desligá-lo, momento em que ele deixa de pegar o caso real.

2. **Aprovação por ausência de dado é registrada como tal.** É o campo
   `apurado`. Um gate que aprova em silêncio quando não sabe é indistinguível
   de um gate que funciona — e some do relatório exatamente na execução em que
   a fonte caiu, que é quando o risco é maior, não menor.

3. **Só a revogação TOTAL do artigo reprova.** Revogar um inciso não invalida o
   caput: o art. 8º da Lei 8.112/1990 tem inciso revogado e caput em pleno
   vigor. Tratar os dois como um só faria o gate reprovar toda questão que cite
   o artigo.

Ver docs/tranferencia-subjetivas/04-validacao-e-auditoria.md §2.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..utils.citation_validator import ResultadoVerificacao
from ..utils.document_scope_validator import (
    LABEL_LASTRO_AUSENTE,
    DocumentScopeValidationResult,
)

# Interruptor de fase. Enquanto `True`, nenhum gate devolve `bloqueante=True`.
#
# Não é configuração de ambiente de propósito: virar o bloqueio é decisão de
# política, tomada sobre a série histórica do painel de métricas (F9), e deve
# ser um commit revisável — não uma variável que alguém liga em produção sem
# ninguém ver.
MODO_OBSERVACAO = True


@dataclass(frozen=True)
class GateResult:
    """
    Veredicto de um gate.

    `aprovado` e `apurado` são independentes de propósito. As combinações que
    importam:

    | aprovado | apurado | significado |
    |---|---|---|
    | True | True | apurou e está limpo |
    | True | False | **não havia o que apurar** — não é aprovação por mérito |
    | False | True | apurou e encontrou o defeito |
    """

    gate_id: str
    aprovado: bool
    motivo: str
    apurado: bool = True
    bloqueante: bool = False
    detalhes: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "gate": self.gate_id,
            "aprovado": self.aprovado,
            "apurado": self.apurado,
            "bloqueante": self.bloqueante,
            "motivo": self.motivo,
            "detalhes": self.detalhes,
        }


def _passou(gate_id: str, motivo: str, **detalhes: Any) -> GateResult:
    return GateResult(gate_id, True, motivo, detalhes=detalhes)


def _reprovou(gate_id: str, motivo: str, **detalhes: Any) -> GateResult:
    # `bloqueante` fica em False enquanto MODO_OBSERVACAO valer. A reprovação é
    # registrada e medida; ela não interrompe a geração.
    return GateResult(
        gate_id,
        False,
        motivo,
        bloqueante=not MODO_OBSERVACAO,
        detalhes=detalhes,
    )


def _sem_dado(gate_id: str, motivo: str, **detalhes: Any) -> GateResult:
    """Aprovação por ausência de dado, marcada como tal (decisão 2)."""
    return GateResult(gate_id, True, motivo, apurado=False, detalhes=detalhes)


def gate_norma_revogada(legislacao_consultada: list[dict] | None) -> GateResult:
    """
    Dispositivo revogado usado como fundamento.

    Distingue três ausências que "aprovado" sozinho colapsaria: nenhuma norma
    citada, normas citadas sem vigência apurada (fonte fora do ar ou citação
    sem dispositivo) e normas apuradas e vigentes. Só a terceira é aprovação
    por mérito.
    """
    gid = "revoked_law_use"
    consultadas = list(legislacao_consultada or [])

    if not consultadas:
        return _sem_dado(gid, "nenhuma consulta de vigência nesta geração", citadas=0)

    # `situacao` preenchida = o Senado respondeu sobre este dispositivo.
    # `revogado is None` é "não apurado", diferente de `False` ("apurado e
    # vigente") — a distinção que o campo existe para preservar.
    apuradas = [d for d in consultadas if d.get("situacao")]

    if not apuradas:
        return _sem_dado(
            gid,
            f"{len(consultadas)} norma(s) citada(s), nenhuma com vigência apurada "
            "(fonte não respondeu ou citação sem dispositivo)",
            citadas=len(consultadas),
            apuradas=0,
        )

    # Só `revogado` verdadeiro — a revogação TOTAL do artigo. A apuração já
    # trata revogação de inciso como artigo vigente com partes revogadas.
    revogados = [
        f"{d.get('norma')} art. {d.get('artigo')}" for d in apuradas if d.get("revogado")
    ]
    if revogados:
        return _reprovou(
            gid,
            f"dispositivo revogado usado como fundamento: {', '.join(revogados)}",
            citadas=len(consultadas),
            apuradas=len(apuradas),
            revogados=revogados,
        )

    return _passou(
        gid,
        f"{len(apuradas)} dispositivo(s) com vigência apurada, nenhum revogado",
        citadas=len(consultadas),
        apuradas=len(apuradas),
        revogados=[],
    )


def gate_lastro_do_bundle(resumo_evidencia: dict | None) -> GateResult:
    """
    O material congelado sustenta um padrão de resposta desta modalidade?

    O piso é por modalidade (400/600/800): 500 palavras sustentam uma
    dissertativa e não sustentam uma peça. Quem calcula é
    `bundle_tem_lastro_suficiente`, no congelamento; aqui só se transforma o
    número em veredicto.
    """
    gid = "insufficient_evidence"

    if not resumo_evidencia:
        return _sem_dado(
            gid,
            "nenhum contexto de evidência congelado nesta geração "
            "(fonte oficial indisponível ou pipeline desligado)",
        )

    suficiente = resumo_evidencia.get("lastro_suficiente")
    motivo = str(resumo_evidencia.get("lastro_motivo") or "")
    detalhes = {
        "palavras_totais": resumo_evidencia.get("palavras_totais"),
        "minimo_da_modalidade": resumo_evidencia.get("lastro_minimo_da_modalidade"),
        "itens": resumo_evidencia.get("itens"),
    }

    if suficiente is None:
        return _sem_dado(gid, "lastro do bundle não foi calculado", **detalhes)
    if not suficiente:
        return _reprovou(gid, motivo or "lastro insuficiente", **detalhes)
    return _passou(gid, motivo or "lastro suficiente", **detalhes)


def gate_citacao_sem_lastro(resultado: ResultadoVerificacao | None) -> GateResult:
    """
    Citação que não aparece em nenhuma das fontes recuperadas.

    Indício de invenção — é a verificação antialucinação do doc 04 §1. O lastro
    é a união das três vias: corpus vetorial, jurisprudência recuperada e
    legislação conferida.
    """
    gid = "unsupported_legal_citation"

    if resultado is None:
        return _sem_dado(gid, "verificação de citações não executada")
    if resultado.total_citacoes == 0:
        return _sem_dado(
            gid,
            "nenhuma citação encontrada no padrão de resposta",
            total_citacoes=0,
        )

    detalhes = {
        "total_citacoes": resultado.total_citacoes,
        "verificadas": resultado.verificadas,
        "sem_lastro": resultado.nao_verificadas,
        "taxa_verificacao": round(resultado.taxa_verificacao, 3),
    }

    if resultado.nao_verificadas:
        exemplos = [c.texto_original for c in resultado.citacoes_nao_verificadas[:5]]
        return _reprovou(
            gid,
            f"{resultado.nao_verificadas} de {resultado.total_citacoes} citação(ões) "
            f"sem lastro no material recuperado: {', '.join(exemplos)}",
            **detalhes,
        )

    return _passou(
        gid,
        f"{resultado.verificadas} citação(ões) com lastro no material recuperado",
        **detalhes,
    )


def gate_escopo_documental(resultado: DocumentScopeValidationResult | None) -> GateResult:
    """
    Cobrança ampla com fonte estreita.

    O caso `lastro_ausente` é aprovação **por ausência de dado**, não por
    mérito: sem material recuperado o validador não teve contra o que comparar.
    Antes da F8.3 esse caso devolvia `is_valid=True` com zero issues, e o gate
    construído em cima reportaria verde sem ter medido nada.
    """
    gid = "document_scope_extrapolation"

    if resultado is None:
        return _sem_dado(gid, "validação de escopo documental não executada")

    labels = {issue.label for issue in resultado.issues}
    if labels == {LABEL_LASTRO_AUSENTE}:
        return _sem_dado(
            gid,
            "nenhum material recuperado contra o qual validar o escopo",
            issues=0,
        )

    bloqueantes = [i for i in resultado.issues if i.severity == "bloqueante"]
    avisos = [i for i in resultado.issues if i.severity != "bloqueante"]
    detalhes = {
        "issues": len(resultado.issues),
        "bloqueantes": len(bloqueantes),
        "avisos": len(avisos),
    }

    if bloqueantes:
        secoes = sorted({i.section for i in bloqueantes})
        return _reprovou(
            gid,
            f"{len(bloqueantes)} extrapolação(ões) bloqueante(s) em {', '.join(secoes)}",
            **detalhes,
        )

    if avisos:
        return _passou(gid, f"{len(avisos)} extrapolação(ões) em modo aviso", **detalhes)

    return _passou(gid, "nenhuma extrapolação documental encontrada", **detalhes)
