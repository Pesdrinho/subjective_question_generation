"""
Script de teste final para validar as correções.
"""

import sys
from subjective_question_generation.flow.questao_flow import run_flow

def test_agravo_instrumento():
    """Testa geração de agravo de instrumento."""
    print("=" * 80)
    print("TESTE: Agravo de Instrumento")
    print("=" * 80)
    print()
    
    try:
        result = run_flow(
            disciplina="Direito Civil",
            tipo_questao="peca",
            tipo_peca="agravo_instrumento"
        )
        
        if result.status == "success":
            questao = result.questao_gerada
            print("✅ SUCESSO!")
            print(f"  ID: {questao.id_questao}")
            print(f"  Disciplina: {questao.disciplina}")
            print(f"  Tipo: {questao.tipo_questao}")
            print(f"  Peça: {questao.tipo_peca}")
            print(f"  Texto apoio: {len(questao.texto_apoio)} chars")
            print(f"  Perguntas: {len(questao.perguntas)}")
            print(f"  Padrão resposta: {len(questao.padrao_resposta)} chars")
            print(f"  Quesitos fixos: {len(questao.quesitos_fixos)}")
            print(f"  Quesitos específicos: {len(questao.quesitos_especificos)}")
            print(f"  Tempo: {result.tempo_execucao:.2f}s")
            return True
        else:
            print(f"❌ ERRO: {result.error_type}")
            print(f"   Mensagem: {result.error_message}")
            return False
            
    except Exception as e:
        print(f"❌ EXCEÇÃO: {type(e).__name__}")
        print(f"   Mensagem: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    sucesso = test_agravo_instrumento()
    sys.exit(0 if sucesso else 1)

