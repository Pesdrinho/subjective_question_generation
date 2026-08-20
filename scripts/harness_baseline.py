#!/usr/bin/env python3
"""
Harness de medição — a régua do projeto de fontes jurídicas.

Roda um lote de gerações sobre uma matriz fixa de configurações e grava um
JSON comparável. É executado antes de ligar as fontes (linha de base) e de
novo ao fim das fases 2b, 4 e 6, sempre com o mesmo comando.

    python scripts/harness_baseline.py --out docs/tranferencia-subjetivas/baseline/f0.json

Por que existe
--------------
"Meça antes, meça depois, com as mesmas quatro linhas." O valor de toda a
migração só fica visível se houver número de partida; sem ele o projeto vira
questão de fé. Ver docs/tranferencia-subjetivas/04-validacao-e-auditoria.md §5.

A métrica que decide
--------------------
`jurisprudencia_recuperada_usada` é a linha que mede se a integração está de
fato acontecendo. No serviço oral, foi ela que revelou que a pesquisa em fonte
oficial era paga, auditada — e ignorada pelo gerador, que escolhia o tema por
conta própria na base vetorial. **Se ela continuar vazia depois de ligar as
fontes, o resto das métricas não significa nada.**

Ela é calculada por adesão material: os termos distintivos da âncora aparecem
no texto de apoio efetivamente gerado? Um teste que só verifica se a âncora
está no prompt aprovaria exatamente o defeito que ela existe para pegar.

Estado das métricas
-------------------
As métricas que dependem de módulos ainda não portados devolvem `None`, não
zero. `None` é "não medido"; zero é "medido e deu zero". Confundir os dois
faria a linha de base parecer melhor do que é.
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from dotenv import load_dotenv

load_dotenv(RAIZ / ".env")

from subjective_question_generation.flow_executor import run_flow

# Matriz de cobertura: as 8 configurações do serviço.
#
# As disciplinas são fixas de propósito, representando famílias diferentes
# (constitucional, civil, processual, penal), porque o orçamento de execuções
# obriga regressão por amostragem — ver doc 06 §7. Fixá-las é o que torna duas
# medições comparáveis; sortear a cada rodada não seria.
MATRIZ: list[dict[str, Any]] = [
    {"disciplina": "Direito Constitucional", "tipo_questao": "padrao", "tipo_peca": None},
    {"disciplina": "Direito Civil", "tipo_questao": "padrao", "tipo_peca": None},
    {"disciplina": "Direito Administrativo", "tipo_questao": "parecer", "tipo_peca": None},
    {"disciplina": "Direito Tributário", "tipo_questao": "parecer", "tipo_peca": None},
    {"disciplina": "Direito Processual Civil", "tipo_questao": "peca", "tipo_peca": "peticao_inicial"},
    {"disciplina": "Direito Civil", "tipo_questao": "peca", "tipo_peca": "contestacao"},
    {"disciplina": "Direito Administrativo", "tipo_questao": "peca", "tipo_peca": "apelacao"},
    {"disciplina": "Direito Processual Civil", "tipo_questao": "peca", "tipo_peca": "agravo_instrumento"},
    {"disciplina": "Direito Tributário", "tipo_questao": "peca", "tipo_peca": "recurso_especial"},
    {"disciplina": "Direito Constitucional", "tipo_questao": "peca", "tipo_peca": "recurso_extraordinario"},
]

# ---------------------------------------------------------------- métricas


_PALAVRA = re.compile(r"[a-zà-ú]{5,}", re.IGNORECASE)

_RUIDO = {
    "sobre", "quando", "porque", "assim", "ainda", "entre", "desde", "cujo",
    "qual", "quais", "deve", "devem", "podera", "poderao", "conforme", "sendo",
    "havia", "houve", "todos", "todas", "outro", "outra", "mesmo", "mesma",
    "direito", "juridico", "juridica", "questao", "caso", "situacao", "acerca",
}


def _termos_distintivos(texto: str, limite: int = 25) -> set[str]:
    """Palavras de conteúdo, sem acento, úteis para medir adesão material."""
    import unicodedata

    normalizado = unicodedata.normalize("NFKD", texto.lower())
    normalizado = "".join(c for c in normalizado if not unicodedata.combining(c))
    palavras = [p for p in _PALAVRA.findall(normalizado) if p not in _RUIDO]

    frequencia: dict[str, int] = {}
    for p in palavras:
        frequencia[p] = frequencia.get(p, 0) + 1

    ordenadas = sorted(frequencia, key=lambda p: (-frequencia[p], p))
    return set(ordenadas[:limite])


def _jurisprudencia_usada(questao: dict[str, Any]) -> bool | None:
    """
    A âncora recuperada chegou ao texto de apoio gerado?

    Devolve `None` enquanto não houver âncora: responder "não" confundiria
    "ainda não implementado" com "implementado e ignorado", que é exatamente a
    distinção que esta métrica existe para preservar.

    **Antes da fase de injeção, esta linha deve dar ~0.** A âncora é
    recuperada, escolhida e congelada, mas nenhum prompt a lê — então qualquer
    sobreposição é coincidência de vocabulário jurídico. Esse zero é o número
    de partida contra o qual a injeção será medida, e é o mesmo zero que, no
    serviço oral, revelou que a pesquisa era paga e ignorada.
    """
    aderencia = _aderencia_da_ancora(questao)
    if aderencia is None:
        return None

    # Um terço dos termos distintivos é sinal de derivação, não de coincidência
    # de vocabulário jurídico geral.
    #
    # ⚠️ O limiar é mantido para que a linha continue comparável com as cinco
    # medições anteriores. Ele é grosseiro: em 20/08/2026 os valores medidos
    # foram 24, 24, 28, 28, 32, 40 e 72% — cinco dos sete a menos de dez pontos
    # do corte, de modo que o booleano vira cara-ou-coroa perto da fronteira.
    # Por isso `_aderencia_da_ancora` passou a ser reportada junto: a fração
    # diz quantos passaram, a distribuição diz o quanto se passou perto.
    return aderencia >= 0.33


def _aderencia_da_ancora(questao: dict[str, Any]) -> float | None:
    """
    Quanto do vocabulário distintivo da âncora reaparece no texto gerado.

    É a grandeza contínua por trás de `_jurisprudencia_usada`. Existe separada
    porque um booleano de limiar descarta justamente a informação de que se
    precisa para saber se o limiar está no lugar certo.
    """
    evidencias = questao.get("evidencias_auditoria") or {}
    texto_ancora = evidencias.get("ancora_renderizada") or ""

    if not texto_ancora.strip():
        return None

    termos = _termos_distintivos(texto_ancora)
    if not termos:
        return None

    texto_apoio = _termos_distintivos(questao.get("texto_apoio") or "", limite=200)
    return len(termos & texto_apoio) / len(termos)


def _citacoes_sem_lastro(questao: dict[str, Any]) -> int | None:
    """Disponível a partir da Fase 5 (citation_validator)."""
    auditoria = questao.get("evidencias_auditoria") or {}
    valor = (auditoria.get("citacoes") or {}).get("sem_lastro")
    return valor if isinstance(valor, int) else None


def _dispositivos_revogados(questao: dict[str, Any]) -> int | None:
    """Disponível a partir da Fase 2b (Senado)."""
    auditoria = questao.get("evidencias_auditoria") or {}
    revogados = (auditoria.get("fontes_juridicas") or {}).get("dispositivos_revogados")
    return len(revogados) if isinstance(revogados, list) else None


def _issues_bloqueantes_escopo(questao: dict[str, Any]) -> int | None:
    """Disponível a partir da Fase 5 (document_scope_validator)."""
    auditoria = questao.get("evidencias_auditoria") or {}
    issues = (auditoria.get("escopo_documental") or {}).get("issues")
    if not isinstance(issues, list):
        return None
    return sum(1 for i in issues if i.get("severidade") == "bloqueante")


def _normas_citadas(questao: dict[str, Any]) -> int | None:
    """Disponível a partir da Fase 2a (extrator de citação de norma)."""
    auditoria = questao.get("evidencias_auditoria") or {}
    legislacao = (auditoria.get("fontes_juridicas") or {}).get("legislacao")
    return len(legislacao) if isinstance(legislacao, list) else None


def _normas_com_vigencia_apurada(questao: dict[str, Any]) -> int | None:
    """
    Normas cujo dispositivo teve a vigência efetivamente apurada.

    Exige artigo citado: sem dispositivo não há vigência a apurar, e isso não
    é falha.
    """
    legislacao = _legislacao(questao)
    if legislacao is None:
        return None
    return sum(1 for d in legislacao if d.get("situacao"))


def _legislacao(questao: dict[str, Any]) -> list[dict[str, Any]] | None:
    auditoria = questao.get("evidencias_auditoria") or {}
    legislacao = (auditoria.get("fontes_juridicas") or {}).get("legislacao")
    return legislacao if isinstance(legislacao, list) else None


def _normas_inexistentes(questao: dict[str, Any]) -> int | None:
    """
    **A métrica de invenção de legislação.**

    A base oficial do Senado respondeu e não há norma federal com aquele número
    e ano. Diferente de "fonte fora do ar" (`norma_encontrada is None`), que não
    diz nada sobre a existência.

    Na primeira medição isto pegou `Lei 4.500/2022` — a Lei 4.500 é de 1964.
    """
    legislacao = _legislacao(questao)
    if legislacao is None:
        return None
    return sum(1 for d in legislacao if d.get("norma_encontrada") is False)


def medir(config: dict[str, Any], resultado: dict[str, Any], duracao: float) -> dict[str, Any]:
    questao = resultado.get("questao_gerada") or {}
    uso = resultado.get("uso_tokens") or {}

    return {
        **config,
        "status": resultado.get("status"),
        "erro": resultado.get("mensagem") if resultado.get("status") == "error" else None,
        "duracao_segundos": round(duracao, 2),
        "id_questao": resultado.get("id_questao"),
        # Forma da saída
        "texto_apoio_chars": len(questao.get("texto_apoio") or ""),
        "padrao_resposta_chars": len(questao.get("padrao_resposta") or ""),
        "num_perguntas": len(questao.get("perguntas") or []),
        "num_quesitos_especificos": len(questao.get("quesitos_especificos") or []),
        "num_referencias_rag": len(questao.get("referencias_rag") or []),
        # Custo
        "tokens_entrada": uso.get("tokens_entrada"),
        "tokens_saida": uso.get("tokens_saida"),
        "tokens_total": uso.get("tokens_total"),
        "chamadas_llm": uso.get("chamadas"),
        # Qualidade de lastro. None = ainda não medível nesta fase.
        "jurisprudencia_recuperada_usada": _jurisprudencia_usada(questao),
        "aderencia_ancora": _aderencia_da_ancora(questao),
        "citacoes_sem_lastro": _citacoes_sem_lastro(questao),
        "normas_citadas": _normas_citadas(questao),
        "normas_com_vigencia_apurada": _normas_com_vigencia_apurada(questao),
        "normas_inexistentes": _normas_inexistentes(questao),
        "dispositivos_revogados_citados": _dispositivos_revogados(questao),
        "issues_bloqueantes_escopo": _issues_bloqueantes_escopo(questao),
    }


# ---------------------------------------------------------------- agregação


def _media(valores: list[Any]) -> float | None:
    numeros = [v for v in valores if isinstance(v, (int, float))]
    return round(statistics.mean(numeros), 1) if numeros else None


def _mediana(valores: list[Any]) -> float | None:
    numeros = [v for v in valores if isinstance(v, (int, float))]
    return round(statistics.median(numeros), 3) if numeros else None


def _fracao(valores: list[Any]) -> str | None:
    """'4/5' — e None quando nenhuma execução conseguiu medir."""
    medidos = [v for v in valores if v is not None]
    if not medidos:
        return None
    return f"{sum(1 for v in medidos if v)}/{len(medidos)}"


def agregar(execucoes: list[dict[str, Any]]) -> dict[str, Any]:
    sucessos = [e for e in execucoes if e["status"] == "success"]
    duracoes = sorted(e["duracao_segundos"] for e in sucessos)

    def percentil(p: float) -> float | None:
        if not duracoes:
            return None
        return duracoes[min(int(len(duracoes) * p), len(duracoes) - 1)]

    return {
        "execucoes_bem_sucedidas": f"{len(sucessos)}/{len(execucoes)}",
        "jurisprudencia_recuperada_usada": _fracao(
            [e["jurisprudencia_recuperada_usada"] for e in execucoes]
        ),
        # A distribuição por trás da fração acima. Sem ela, um lote inteiro
        # a 32% e outro a 5% aparecem idênticos: ambos "0/7".
        "aderencia_ancora_mediana": _mediana(
            [e.get("aderencia_ancora") for e in execucoes]
        ),
        "aderencia_ancora_valores": sorted(
            round(e["aderencia_ancora"], 2)
            for e in execucoes
            if isinstance(e.get("aderencia_ancora"), float)
        ),
        "citacoes_sem_lastro_media": _media([e["citacoes_sem_lastro"] for e in execucoes]),
        "normas_citadas_media": _media([e["normas_citadas"] for e in execucoes]),
        "normas_com_vigencia_apurada_media": _media(
            [e["normas_com_vigencia_apurada"] for e in execucoes]
        ),
        "normas_inexistentes_total": (
            sum(e["normas_inexistentes"] for e in execucoes if e["normas_inexistentes"] is not None)
            if any(e["normas_inexistentes"] is not None for e in execucoes)
            else None
        ),
        "dispositivos_revogados_media": _media(
            [e["dispositivos_revogados_citados"] for e in execucoes]
        ),
        "issues_bloqueantes_escopo_media": _media(
            [e["issues_bloqueantes_escopo"] for e in execucoes]
        ),
        "tokens_entrada_media": _media([e["tokens_entrada"] for e in sucessos]),
        "tokens_saida_media": _media([e["tokens_saida"] for e in sucessos]),
        "latencia_p50": percentil(0.5),
        "latencia_p95": percentil(0.95),
        "referencias_rag_media": _media([e["num_referencias_rag"] for e in sucessos]),
    }


# ---------------------------------------------------------------- execução


def _revisao_git() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ, text=True
        ).strip()
    except Exception:
        return "desconhecida"


def executar(matriz: list[dict[str, Any]], rotulo: str) -> dict[str, Any]:
    execucoes: list[dict[str, Any]] = []

    for i, config in enumerate(matriz, 1):
        descricao = f"{config['tipo_questao']}" + (
            f"/{config['tipo_peca']}" if config["tipo_peca"] else ""
        )
        print(f"\n[{i}/{len(matriz)}] {config['disciplina']} · {descricao}", flush=True)

        inicio = time.time()
        try:
            resultado = run_flow(dict(config))
        except Exception as e:
            # O harness nunca pode morrer no meio do lote: cada execução
            # perdida é orçamento que não volta.
            resultado = {"status": "error", "mensagem": f"{type(e).__name__}: {e}"}
        duracao = time.time() - inicio

        medida = medir(config, resultado, duracao)
        execucoes.append(medida)

        marca = "✅" if medida["status"] == "success" else "❌"
        print(
            f"    {marca} {medida['status']} · {medida['duracao_segundos']}s"
            f" · {medida['tokens_total'] or '?'} tokens"
            f" · {medida['num_referencias_rag']} refs RAG",
            flush=True,
        )
        if medida["erro"]:
            print(f"       {medida['erro'][:160]}", flush=True)

    return {
        "rotulo": rotulo,
        "momento": datetime.now(timezone.utc).isoformat(),
        "revisao_git": _revisao_git(),
        "python": platform.python_version(),
        "resumo": agregar(execucoes),
        "execucoes": execucoes,
    }


def imprimir_resumo(relatorio: dict[str, Any]) -> None:
    print("\n" + "=" * 74)
    print(f"RESUMO — {relatorio['rotulo']}  ({relatorio['revisao_git']})")
    print("=" * 74)
    for chave, valor in relatorio["resumo"].items():
        exibido = "não medido" if valor is None else valor
        print(f"  {chave:38s} {exibido}")
    print("=" * 74)
    print(
        "\n'não medido' significa que o módulo responsável ainda não foi portado.\n"
        "Não confunda com zero: zero é medido e deu zero."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True, help="Arquivo JSON de saída")
    parser.add_argument("--rotulo", default="baseline", help="Nome da medição (ex.: baseline, pos-f6)")
    parser.add_argument("--limite", type=int, help="Rodar só as N primeiras configurações")
    parser.add_argument(
        "--modalidade",
        choices=["padrao", "parecer", "peca"],
        help="Restringir a uma modalidade",
    )
    args = parser.parse_args()

    matriz = MATRIZ
    if args.modalidade:
        matriz = [c for c in matriz if c["tipo_questao"] == args.modalidade]
    if args.limite:
        matriz = matriz[: args.limite]

    print(f"Harness de medição · {len(matriz)} execuções · rótulo '{args.rotulo}'")

    relatorio = executar(matriz, args.rotulo)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")

    imprimir_resumo(relatorio)
    print(f"\n💾 {args.out}")

    return 0 if relatorio["resumo"]["execucoes_bem_sucedidas"].split("/")[0] != "0" else 1


if __name__ == "__main__":
    raise SystemExit(main())
