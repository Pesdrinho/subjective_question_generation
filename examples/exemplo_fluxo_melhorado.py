"""
Exemplo de uso do sistema de fluxo melhorado com logs estruturados.

Este exemplo demonstra como usar as melhorias implementadas:
- Propagação automática de dados entre etapas
- Logs estruturados e informativos
- Validação automática de requisitos
- Sistema de debugging avançado
"""

import sys
from pathlib import Path

# Adicionar src ao path para importações
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root / "src"))

from subjective_question_generation.flow.questao_flow import run_flow
from subjective_question_generation.flow_logging.enhanced_flow_logger import EnhancedFlowLogger


def exemplo_basico():
    """Exemplo de execução básica com logs melhorados."""
    print("🚀 EXEMPLO BÁSICO - Sistema de Fluxo Melhorado")
    print("=" * 60)
    
    try:
        # Execução simples - logs automáticos aparecerão
        result = run_flow(
            disciplina="Direito Civil",
            tipo_questao="padrao"
        )
        
        print(f"\n✅ Execução concluída!")
        print(f"📊 Status: {result.status}")
        print(f"⏱️ Tempo: {result.tempo_execucao:.2f}s")
        
        if result.status == "success":
            print(f"🆔 ID da Questão: {result.questao_gerada.id_questao}")
            print(f"📝 Texto de Apoio: {len(result.questao_gerada.texto_apoio)} caracteres")
            print(f"❓ Número de Perguntas: {len(result.questao_gerada.perguntas)}")
            print(f"📋 Quesitos Específicos: {len(result.questao_gerada.quesitos_especificos)}")
        
    except Exception as e:
        print(f"❌ Erro: {e}")


def exemplo_debug_avancado():
    """Exemplo com debugging avançado para análise detalhada."""
    print("\n🔍 EXEMPLO DEBUGGING AVANÇADO")
    print("=" * 60)
    
    try:
        # Configurar logger avançado para debugging
        enhanced_logger = EnhancedFlowLogger(debug_mode=True)
        
        print("📋 Logger avançado configurado para debugging detalhado...")
        
        # Execução com logging avançado
        result = run_flow(
            disciplina="Direito Constitucional",
            tipo_questao="parecer"
        )
        
        # Salvar relatório completo de debugging
        debug_file = enhanced_logger.save_execution_debug()
        
        print(f"\n🔍 DEBUG AVANÇADO CONCLUÍDO!")
        print(f"📊 Status: {result.status}")
        print(f"💾 Relatório salvo em: {debug_file}")
        
        # Mostrar resumo da execução
        summary = enhanced_logger._generate_execution_summary()
        print(f"📈 Total de Etapas: {summary['total_steps']}")
        print(f"📋 Etapas Executadas: {', '.join(summary['steps_executed'])}")
        
    except Exception as e:
        print(f"❌ Erro no debugging avançado: {e}")


def exemplo_comparacao_logs():
    """Exemplo mostrando a diferença nos logs antes e depois das melhorias."""
    print("\n📊 COMPARAÇÃO: LOGS ANTES vs DEPOIS")
    print("=" * 60)
    
    print("❌ ANTES das melhorias:")
    print("   🔄 Nó: selecionar_prompts")
    print("   ✅ Prompts selecionados")
    print("   [Sem visibilidade do que foi passado]")
    
    print("\n✅ DEPOIS das melhorias:")
    print("   🚀 INICIANDO ETAPA: SELECIONAR_PROMPTS")
    print("   📊 ESTADO ATUAL:")
    print("     📚 Disciplina: Direito Civil")
    print("     📋 Tipo: padrao")
    print("     🆔 Execution ID: abc123")
    print("   ✅ ETAPA selecionar_prompts: Todos os campos obrigatórios presentes")
    print("   ")
    print("   📤 SAÍDA DA ETAPA selecionar_prompts:")
    print("     🆕 prompts: 4 items")
    print("     🆕 quesitos_fixos_config: 1 items")
    print("   ")
    print("   ✅ FINALIZANDO ETAPA: SELECIONAR_PROMPTS")
    print("   ─────────────────────────")


def demonstrar_melhorias():
    """Demonstração das principais melhorias implementadas."""
    print("\n🎯 PRINCIPAIS MELHORIAS IMPLEMENTADAS")
    print("=" * 60)
    
    melhorias = [
        {
            "titulo": "🔄 Propagação Automática de Dados",
            "beneficio": "Eliminação de perda de dados entre etapas",
            "antes": "Manual, propenso a erros",
            "depois": "Automático, preserva todos os campos"
        },
        {
            "titulo": "📊 Logs Estruturados",
            "beneficio": "Visibilidade completa do fluxo de dados",
            "antes": "Logs verbosos e pouco informativos",
            "depois": "Logs concisos com informações essenciais"
        },
        {
            "titulo": "✅ Validação Automática",
            "beneficio": "Detecção precoce de problemas",
            "antes": "Falhas silenciosas",
            "depois": "Validação de requisitos por etapa"
        },
        {
            "titulo": "🔧 Variáveis nos Prompts",
            "beneficio": "Substituição correta de variáveis",
            "antes": "Inconsistência na sintaxe",
            "depois": "Padronização e funcionamento correto"
        }
    ]
    
    for melhoria in melhorias:
        print(f"\n{melhoria['titulo']}")
        print(f"   💡 Benefício: {melhoria['beneficio']}")
        print(f"   ❌ Antes: {melhoria['antes']}")
        print(f"   ✅ Depois: {melhoria['depois']}")


def main():
    """Função principal que executa todos os exemplos."""
    print("🎉 SISTEMA DE FLUXO MELHORADO - DEMONSTRAÇÃO COMPLETA")
    print("=" * 80)
    
    # Demonstrar as melhorias
    demonstrar_melhorias()
    
    # Comparação de logs
    exemplo_comparacao_logs()
    
    # Exemplos práticos (comentados para não executar automaticamente)
    print("\n📝 EXEMPLOS PRÁTICOS:")
    print("   Para executar os exemplos práticos, descomente as linhas abaixo:")
    print("   # exemplo_basico()")
    print("   # exemplo_debug_avancado()")
    
    # Descomente para executar:
    # exemplo_basico()
    # exemplo_debug_avancado()
    
    print("\n🎯 CONCLUSÃO:")
    print("   ✅ Sistema robusto e confiável")
    print("   ✅ Debugging facilitado")
    print("   ✅ Manutenibilidade melhorada")
    print("   ✅ Código limpo e modular")


if __name__ == "__main__":
    main() 