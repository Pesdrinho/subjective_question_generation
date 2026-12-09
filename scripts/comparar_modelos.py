#!/usr/bin/env python3
"""
Comparação entre modelos candidatos (doc 06 §7) — F9.3.

    python scripts/comparar_modelos.py --modelo google/gemini-3-flash-preview \
        --out outputs/baseline/modelos/gemini-3-flash.json

Roda as **mesmas 4 configurações** em um modelo, gravando o resultado por
execução. Um processo por modelo, de propósito: o `_LLMPreguicoso` guarda o
cliente construído no primeiro uso, e trocar de modelo dentro do mesmo processo
serviria silenciosamente o modelo anterior. Processo separado também isola
falha de um candidato das medições dos outros.

## Dois eixos, não um

A lição do doc 06 §7, medida em 10/08/2026: o modelo mais forte escreveu uma
questão visivelmente mais rica — quatro citações contra uma — e **falhou em dois
terços das execuções**. Uma tabela que registre só a nota da melhor saída
esconde exatamente o que decide a escolha.

Por isso cada execução grava sucesso/erro, e o resumo traz taxa de sucesso ao
lado da qualidade. Um modelo excelente que falha um terço das vezes não serve
para uma etapa que não admite substituto.

## O que conta como qualidade aqui

Nada de nota subjetiva. Só o que já é medido deterministicamente pelo pipeline:
citações sem lastro, issues bloqueantes de escopo, normas inexistentes e adesão
ao material pesquisado. São as mesmas réguas do painel, aplicadas a um lote menor.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent.parent

# Preço por token no OpenRouter, consultado em 20/08/2026. Serve para estimar o
# custo do lote; não substitui a fatura.
PRECO_POR_MILHAO: dict[str, tuple[float, float]] = {
    "google/gemini-3-flash-preview": (0.50, 3.00),
    "openai/gpt-5.1": (1.25, 10.00),
    "anthropic/claude-sonnet-5": (2.00, 10.00),
}

# Quatro configurações, cobrindo as três modalidades. As duas peças são as que
# recuperaram material de forma mais consistente nas medições anteriores — sem
# material, metade das réguas de qualidade devolve "não apurado" e a comparação
# perde justamente o que se quer comparar.
CONFIGURACOES: list[dict[str, Any]] = [
    {"disciplina": "Direito Constitucional", "tipo_questao": "padrao", "tipo_peca": None},
    {"disciplina": "Direito Tributário", "tipo_questao": "parecer", "tipo_peca": None},
    {
        "disciplina": "Direito Processual Civil",
        "tipo_questao": "peca",
        "tipo_peca": "agravo_instrumento",
    },
    {
        "disciplina": "Direito Constitucional",
        "tipo_questao": "peca",
        "tipo_peca": "recurso_extraordinario",
    },
]


def _harness():
    """Reusa as métricas do harness em vez de reimplementá-las."""
    spec = importlib.util.spec_from_file_location("hb", RAIZ / "scripts" / "harness_baseline.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _custo(modelo: str, entrada: int | None, saida: int | None) -> float | None:
    preco = PRECO_POR_MILHAO.get(modelo)
    if not preco or entrada is None or saida is None:
        return None
    return round(entrada * preco[0] / 1e6 + saida * preco[1] / 1e6, 4)


def executar(modelo: str) -> dict[str, Any]:
    # Antes de qualquer import do pacote: o proxy lê a variável na primeira
    # chamada, e o `.env` não pode sobrescrever a escolha do operador.
    os.environ["LLM_MODEL_GERACAO"] = modelo

    hb = _harness()
    from subjective_question_generation.flow_executor import run_flow

    execucoes: list[dict[str, Any]] = []
    for i, config in enumerate(CONFIGURACOES, 1):
        rotulo = f"{config['disciplina']} · {config['tipo_questao']}"
        if config.get("tipo_peca"):
            rotulo += f"/{config['tipo_peca']}"
        print(f"[{i}/{len(CONFIGURACOES)}] {modelo} · {rotulo}")

        inicio = time.time()
        try:
            resultado = run_flow(dict(config))
        except Exception as e:  # falha do candidato é DADO, não interrupção
            resultado = {"status": "error", "error_message": f"{type(e).__name__}: {e}"}
        duracao = round(time.time() - inicio, 2)

        questao = resultado.get("questao_gerada") or {}
        if hasattr(questao, "model_dump"):
            questao = questao.model_dump()
        uso = resultado.get("uso_tokens") or {}
        entrada, saida = uso.get("tokens_entrada"), uso.get("tokens_saida")

        execucoes.append(
            {
                **config,
                "status": resultado.get("status"),
                "erro": (resultado.get("error_message") or "")[:200] or None,
                "duracao_segundos": duracao,
                "tokens_entrada": entrada,
                "tokens_saida": saida,
                "custo_usd": _custo(modelo, entrada, saida),
                "padrao_resposta_chars": len(questao.get("padrao_resposta") or ""),
                "num_perguntas": len(questao.get("perguntas") or []),
                # Qualidade, pelas mesmas réguas do painel.
                "aderencia_material": hb._aderencia_do_material(questao),
                "citacoes_sem_lastro": hb._citacoes_sem_lastro(questao),
                "normas_inexistentes": hb._normas_inexistentes(questao),
                "issues_bloqueantes_escopo": hb._issues_bloqueantes_escopo(questao),
            }
        )
        estado = "✅" if resultado.get("status") == "success" else "❌"
        print(f"    {estado} {duracao}s · {entrada or '?'}/{saida or '?'} tokens")

    return {
        "modelo": modelo,
        "gerado_em": datetime.now(timezone.utc).isoformat(),
        "revisao_git": hb._revisao_git(),
        "execucoes": execucoes,
        "resumo": resumir(execucoes),
    }


def resumir(execucoes: list[dict[str, Any]]) -> dict[str, Any]:
    sucessos = [e for e in execucoes if e["status"] == "success"]
    hb = _harness()

    def media(chave: str) -> float | None:
        return hb._media([e[chave] for e in sucessos])

    custos = [e["custo_usd"] for e in sucessos if e["custo_usd"] is not None]
    return {
        # EIXO 1 — serve para uma etapa sem substituto?
        "taxa_sucesso": f"{len(sucessos)}/{len(execucoes)}",
        "latencia_media": media("duracao_segundos"),
        "custo_total_usd": round(sum(custos), 4) if custos else None,
        # EIXO 2 — a saída é melhor?
        "aderencia_material_media": media("aderencia_material"),
        "citacoes_sem_lastro_media": media("citacoes_sem_lastro"),
        "issues_bloqueantes_escopo_media": media("issues_bloqueantes_escopo"),
        "normas_inexistentes_total": sum(
            e["normas_inexistentes"] for e in sucessos if e["normas_inexistentes"] is not None
        ),
        "padrao_resposta_chars_medio": media("padrao_resposta_chars"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modelo", required=True, help="ID do modelo no OpenRouter")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    relatorio = executar(args.modelo)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n=== {args.modelo} ===")
    for chave, valor in relatorio["resumo"].items():
        print(f"  {chave:<34} {valor}")
    print(f"\n💾 {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
