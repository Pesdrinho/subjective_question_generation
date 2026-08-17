#!/usr/bin/env python
"""Generate 3 test questions with different disciplines and types."""

from dotenv import load_dotenv

load_dotenv()

from subjective_question_generation.flow.questao_flow import run_flow

CONFIGS = [
    {
        "label": "1/3 PADRAO - Direito Constitucional",
        "disciplina": "Direito Constitucional",
        "tipo_questao": "padrao",
        "tipo_peca": None,
    },
    {
        "label": "2/3 PARECER - Direito Administrativo",
        "disciplina": "Direito Administrativo",
        "tipo_questao": "parecer",
        "tipo_peca": None,
    },
    {
        "label": "3/3 PECA (apelacao) - Direito Penal",
        "disciplina": "Direito Penal",
        "tipo_questao": "peca",
        "tipo_peca": "apelacao",
    },
]


def main():
    results = []
    for cfg in CONFIGS:
        print(f"\n{'='*60}")
        print(f"  {cfg['label']}")
        print(f"{'='*60}")
        try:
            result = run_flow(
                disciplina=cfg["disciplina"],
                tipo_questao=cfg["tipo_questao"],
                tipo_peca=cfg["tipo_peca"],
            )
            results.append((cfg["label"], result))
            if result.status == "success":
                print(f"  OK  {result.tempo_execucao:.1f}s  {result.arquivo_salvo}")
            else:
                print(f"  FAIL  {result.error_type}: {result.error_message}")
        except Exception as e:
            print(f"  ERROR  {e}")
            results.append((cfg["label"], None))

    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    for label, r in results:
        if r and r.status == "success":
            print(f"  OK   {label}  ->  {r.arquivo_salvo}")
        else:
            err = r.error_message if r else "exception"
            print(f"  FAIL {label}  ->  {err}")


if __name__ == "__main__":
    main()
