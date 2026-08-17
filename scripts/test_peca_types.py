"""
Test script to check texto_apoio truncation across peca subtypes.

Tests 5 peca subtypes (skipping apelacao, already known to fail)
with different legal disciplines to detect the truncation bug.
"""

import sys
import time
from pathlib import Path

# Ensure the package is importable
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root / "src"))

from subjective_question_generation.flow_executor import run_flow

# -------------------------------------------------------
# Test matrix: (peca_subtype, discipline)
# -------------------------------------------------------
TEST_CASES = [
    ("peticao_inicial",       "Direito Processual Civil"),
    ("contestacao",           "Direito Tributário"),
    ("agravo_instrumento",    "Direito Ambiental"),
    ("recurso_especial",      "Direito do Trabalho"),
    ("recurso_extraordinario","Direito Empresarial"),
]

TRUNCATION_THRESHOLD = 500  # chars


def run_single_test(tipo_peca: str, disciplina: str) -> dict:
    """Run a single peca generation and capture metrics."""
    payload = {
        "disciplina": disciplina,
        "tipo_questao": "peca",
        "tipo_peca": tipo_peca,
    }

    t0 = time.time()
    try:
        result = run_flow(payload)
    except Exception as exc:
        elapsed = time.time() - t0
        return {
            "tipo_peca": tipo_peca,
            "disciplina": disciplina,
            "status": "EXCEPTION",
            "error": str(exc)[:120],
            "elapsed_s": round(elapsed, 1),
            "texto_apoio_len": 0,
            "texto_apoio_preview": "",
            "truncated": True,
        }

    elapsed = time.time() - t0
    status = result.get("status", "unknown")

    texto_apoio = ""
    texto_apoio_len = 0

    if status == "success":
        questao = result.get("questao_gerada", {})
        texto_apoio = questao.get("texto_apoio", "") or ""
        texto_apoio_len = len(texto_apoio)

    truncated = texto_apoio_len < TRUNCATION_THRESHOLD

    return {
        "tipo_peca": tipo_peca,
        "disciplina": disciplina,
        "status": status,
        "error": result.get("mensagem", "")[:120] if status != "success" else "",
        "elapsed_s": round(elapsed, 1),
        "texto_apoio_len": texto_apoio_len,
        "texto_apoio_preview": texto_apoio[:100].replace("\n", " ") if texto_apoio else "",
        "truncated": truncated,
    }


def print_summary(results: list[dict]) -> None:
    """Print a formatted summary table."""
    sep = "-" * 130
    header = (
        f"{'Peca Subtype':<25} "
        f"{'Discipline':<28} "
        f"{'Status':<10} "
        f"{'Time(s)':<8} "
        f"{'TxtApoio Len':<13} "
        f"{'Flag':<12} "
        f"{'Preview (first 100 chars)'}"
    )

    print("\n")
    print("=" * 130)
    print("  PECA SUBTYPES — texto_apoio TRUNCATION TEST")
    print(f"  Threshold: < {TRUNCATION_THRESHOLD} chars = TRUNCATED")
    print("=" * 130)
    print(header)
    print(sep)

    for r in results:
        flag = "TRUNCATED" if r["truncated"] else "OK"
        if r["status"] != "success":
            flag = f"ERR:{r['status'][:6]}"
        print(
            f"{r['tipo_peca']:<25} "
            f"{r['disciplina']:<28} "
            f"{r['status']:<10} "
            f"{r['elapsed_s']:<8} "
            f"{r['texto_apoio_len']:<13} "
            f"{flag:<12} "
            f"{r['texto_apoio_preview'][:60]}"
        )
        if r["error"]:
            print(f"  {'':>25} ERROR: {r['error']}")

    print(sep)

    # Verdicts
    truncated_count = sum(1 for r in results if r["truncated"] and r["status"] == "success")
    error_count = sum(1 for r in results if r["status"] != "success")
    ok_count = sum(1 for r in results if not r["truncated"] and r["status"] == "success")
    slow_count = sum(1 for r in results if r["elapsed_s"] > 120)

    print(f"\n  SUMMARY: {ok_count} OK | {truncated_count} TRUNCATED | {error_count} ERROR | {slow_count} SLOW (>120s)")
    if truncated_count > 0 or error_count > 0:
        print("  VERDICT: Bug is present — texto_apoio truncation detected across peca subtypes.")
    else:
        print("  VERDICT: All peca subtypes generated texto_apoio above threshold.")
    print()


def main():
    print(f"Starting peca subtype tests at {time.strftime('%H:%M:%S')}...")
    print(f"Running {len(TEST_CASES)} test cases sequentially.\n")

    results = []
    for i, (tipo_peca, disciplina) in enumerate(TEST_CASES, 1):
        print(f"[{i}/{len(TEST_CASES)}] Testing {tipo_peca} with {disciplina}...")
        r = run_single_test(tipo_peca, disciplina)
        results.append(r)
        print(f"  -> {r['status']} | {r['texto_apoio_len']} chars | {r['elapsed_s']}s")

    print_summary(results)


if __name__ == "__main__":
    main()
