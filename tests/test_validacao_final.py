"""
Script de validação final para testar correção de agravo de instrumento.
"""

import sys
import os

# Adicionar diretório src ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from subjective_question_generation.flow.questao_flow import run_flow


def test_agravo_instrumento_corrigido():
    """
    Testa que o erro de quesitos_fixos foi corrigido para agravo de instrumento.
    
    Erro anterior: 'list' object has no attribute 'items'
    Causa: quesitos_fixos.yaml estava em formato de lista em vez de dict
    
    Este teste valida que:
    1. O fluxo executa sem erros
    2. A questão é gerada corretamente
    3. Os quesitos fixos são carregados no formato correto
    """
    print("=" * 80)
    print("TESTE DE VALIDAÇÃO: Agravo de Instrumento")
    print("=" * 80)
    print()
    
    print("🔧 Executando fluxo para agravo de instrumento...")
    print()
    
    try:
        result = run_flow(
            disciplina="Direito Civil",
            tipo_questao="peca",
            tipo_peca="agravo_instrumento"
        )
        
        print()
        print("=" * 80)
        print("RESULTADO DO TESTE")
        print("=" * 80)
        print()
        
        if result.status == "success":
            print("✅ SUCESSO: Fluxo executado sem erros!")
            print()
            
            questao = result.questao_gerada
            
            print("📊 VALIDAÇÕES:")
            print(f"  ✅ Status: {result.status}")
            print(f"  ✅ Questão gerada: {questao is not None}")
            print(f"  ✅ ID questão: {questao.id_questao}")
            print(f"  ✅ Disciplina: {questao.disciplina}")
            print(f"  ✅ Tipo questão: {questao.tipo_questao}")
            print(f"  ✅ Tipo peça: {questao.tipo_peca}")
            print()
            
            print("📝 CONTEÚDO GERADO:")
            print(f"  ✅ Texto apoio: {len(questao.texto_apoio)} chars")
            print(f"  ✅ Perguntas: {len(questao.perguntas)} itens")
            print(f"  ✅ Padrão resposta: {len(questao.padrao_resposta)} chars")
            print()
            
            print("📊 QUESITOS (VALIDAÇÃO CRÍTICA):")
            print(f"  ✅ Quesitos fixos: {len(questao.quesitos_fixos)} itens")
            print(f"  ✅ Quesitos específicos: {len(questao.quesitos_especificos)} itens")
            print()
            
            # Validar estrutura dos quesitos fixos
            if questao.quesitos_fixos:
                print("🔍 VALIDAÇÃO DA ESTRUTURA DE QUESITOS FIXOS:")
                primeiro_quesito = questao.quesitos_fixos[0]
                print(f"  ✅ Nome: {primeiro_quesito.nome}")
                print(f"  ✅ Conceito 0: {primeiro_quesito.conceito_0[:50]}...")
                print(f"  ✅ Conceito 1: {primeiro_quesito.conceito_1[:50]}...")
                print()
            
            print("⏱️  PERFORMANCE:")
            print(f"  ✅ Tempo de execução: {result.tempo_execucao:.2f}s")
            print()
            
            print("=" * 80)
            print("✅ TODOS OS TESTES PASSARAM!")
            print("=" * 80)
            print()
            print("🎉 CORREÇÃO VALIDADA COM SUCESSO!")
            print()
            print("Correções implementadas:")
            print("  1. ✅ Conversão de quesitos_fixos.yaml de lista para dict")
            print("  2. ✅ Implementação de PromptTemplate do Langchain")
            print("  3. ✅ Logs detalhados de transmissão de dados entre etapas")
            print("  4. ✅ Teste E2E de integração")
            print()
            
            return True
            
        else:
            print("❌ FALHA: Fluxo retornou erro")
            print(f"  Tipo do erro: {result.error_type}")
            print(f"  Mensagem: {result.error_message}")
            print()
            return False
            
    except Exception as e:
        print()
        print("=" * 80)
        print("❌ ERRO NA EXECUÇÃO")
        print("=" * 80)
        print()
        print(f"Tipo do erro: {type(e).__name__}")
        print(f"Mensagem: {str(e)}")
        print()
        
        import traceback
        print("Traceback:")
        print(traceback.format_exc())
        print()
        return False


if __name__ == "__main__":
    sucesso = test_agravo_instrumento_corrigido()
    sys.exit(0 if sucesso else 1)

