"""
Script de validação rápida para testar correção de agravo de instrumento.
"""

from subjective_question_generation.flow.questao_flow import run_flow

print("=" * 80)
print("TESTE DE VALIDAÇÃO: Agravo de Instrumento")
print("=" * 80)
print()

print("🔧 Executando fluxo...")
print()

result = run_flow(
    disciplina="Direito Civil",
    tipo_questao="peca",
    tipo_peca="agravo_instrumento"
)

print()
print("=" * 80)
print("RESULTADO")
print("=" * 80)
print()

if result.status == "success":
    print("✅ SUCESSO!")
    questao = result.questao_gerada
    print(f"  ID: {questao.id_questao}")
    print(f"  Texto apoio: {len(questao.texto_apoio)} chars")
    print(f"  Perguntas: {len(questao.perguntas)}")
    print(f"  Padrão resposta: {len(questao.padrao_resposta)} chars")
    print(f"  Quesitos fixos: {len(questao.quesitos_fixos)}")
    print(f"  Quesitos específicos: {len(questao.quesitos_especificos)}")
    print(f"  Tempo: {result.tempo_execucao:.2f}s")
    print()
    print("🎉 CORREÇÃO VALIDADA!")
else:
    print(f"❌ ERRO: {result.error_message}")

