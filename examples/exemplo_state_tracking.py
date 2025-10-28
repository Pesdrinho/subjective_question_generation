"""
Exemplo de uso do StateTracker para visualização do estado do fluxo.

Este exemplo demonstra como acompanhar passo a passo a evolução da questão
jurídica sendo gerada, com salvamento automático em arquivos.
"""

import sys
from pathlib import Path

# Adicionar src ao path para importações
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root / "src"))

from subjective_question_generation.flow.questao_flow import run_flow
from subjective_question_generation.flow_logging.state_tracker import (
    FlowStateTracker, 
    initialize_state_tracking,
    get_tracking_summary
)


def exemplo_tracking_automatico():
    """
    Exemplo de execução com tracking automático de estado.
    
    O StateTracker é automaticamente inicializado e usado durante o fluxo.
    """
    print("🎯 EXEMPLO: TRACKING AUTOMÁTICO DE ESTADO")
    print("=" * 70)
    
    try:
        # Executar fluxo - o tracking é automático
        result = run_flow(
            disciplina="Direito Constitucional",
            tipo_questao="padrao"
        )
        
        print(f"\n✅ EXECUÇÃO CONCLUÍDA!")
        print(f"Status: {result.status}")
        print(f"Tempo: {result.tempo_execucao:.2f}s")
        
        # Obter resumo do tracking
        summary = get_tracking_summary()
        if summary.get("status") != "No tracking initialized":
            print(f"\n📊 RESUMO DO TRACKING:")
            print(f"  🆔 Execution ID: {summary['execution_id']}")
            print(f"  📈 Total de etapas: {summary['current_step']}")
            print(f"  ✅ Última etapa: {summary['latest_step']}")
            print(f"  📊 Progresso: {summary['completion_percentage']:.1f}%")
            print(f"  ⏱️ Tempo total: {summary['elapsed_time']:.2f}s")
            print(f"\n📁 ARQUIVOS GERADOS:")
            print(f"  📄 JSON completo: {summary['files']['json']}")
            print(f"  📖 Arquivo legível: {summary['files']['readable']}")
            
            print(f"\n💡 COMO VISUALIZAR:")
            print(f"  1. Abra o arquivo legível para ver o progresso passo a passo")
            print(f"  2. Use o JSON para análise programática detalhada")
        
    except Exception as e:
        print(f"❌ Erro: {e}")


def exemplo_tracking_customizado():
    """
    Exemplo de uso customizado do StateTracker.
    """
    print("\n🔧 EXEMPLO: TRACKING CUSTOMIZADO")
    print("=" * 70)
    
    try:
        # Inicializar tracker customizado
        custom_tracker = FlowStateTracker(
            execution_id="exemplo_customizado",
            output_dir="meus_estados"
        )
        
        print("📋 Tracker customizado inicializado!")
        print(f"📁 Estados serão salvos em: meus_estados/")
        
        # Executar fluxo (que usará o tracker global)
        result = run_flow(
            disciplina="Direito Penal",
            tipo_questao="parecer"
        )
        
        # Mostrar resumo
        summary = custom_tracker.get_current_summary()
        print(f"\n📊 RESUMO CUSTOMIZADO:")
        print(f"  🆔 ID personalizado: {summary.get('execution_id', 'N/A')}")
        print(f"  📁 Diretório personalizado: meus_estados/")
        
    except Exception as e:
        print(f"❌ Erro no tracking customizado: {e}")


def demonstrar_estrutura_arquivos():
    """
    Demonstra a estrutura dos arquivos gerados pelo StateTracker.
    """
    print("\n📋 ESTRUTURA DOS ARQUIVOS DE ESTADO")
    print("=" * 70)
    
    print("📄 ARQUIVO JSON (flow_state_TIMESTAMP.json):")
    print("""
    {
      "execution_metadata": {
        "execution_id": "flow_20240923_140530",
        "start_time": 1695469530.123,
        "current_time": 1695469545.789,
        "total_steps": 7
      },
      "state_history": [
        {
          "step_number": 1,
          "step_name": "carregar_inputs",
          "step_description": "Inicialização dos dados de entrada...",
          "timestamp": "2024-09-23T14:05:31.456",
          "elapsed_time": 1.23,
          "state_data": {
            "disciplina": {
              "type": "string",
              "content": "Direito Constitucional",
              "preview": "Direito Constitucional"
            }
            // ... mais campos
          },
          "questao_progress": {
            "basic_info": {
              "disciplina": true,
              "tipo_questao": true,
              "tipo_peca": false
            },
            "basic_info_completion": "2/3 (67%)"
            // ... mais categorias
          },
          "metadata": {
            "completion_percentage": 25.5
          }
        }
        // ... mais etapas
      ]
    }
    """)
    
    print("\n📖 ARQUIVO LEGÍVEL (flow_state_readable_TIMESTAMP.txt):")
    print("""
    ====================================================================================================
    RASTREAMENTO DE ESTADO DO FLUXO - ID: flow_20240923_140530
    Gerado em: 2024-09-23 14:07:45
    ====================================================================================================

    🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯 ETAPA 1: CARREGAR_INPUTS 🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯🎯
    Descrição: Inicialização dos dados de entrada e metadados do fluxo
    Timestamp: 2024-09-23T14:05:31.456
    Tempo decorrido: 1.23s
    Progresso geral: 25.5%

    📊 PROGRESSO DA QUESTÃO:
      🔹 Informações básicas: 2/3 (67%)
      🔹 Configuração: 0/2 (0%)
      🔹 Geração de conteúdo: 0/4 (0%)
      🔹 Resultado final: 0/1 (0%)

    📋 ESTADO DETALHADO:
      ✅ disciplina (string):
         📏 Comprimento: 21 caracteres
         👀 Preview: Direito Constitucional
      ✅ tipo_questao (TipoQuestao):
         💭 Valor: padrao
      ❌ tipo_peca: None
      // ... mais campos

    ----------------------------------------------------------------------------------------------------
    """)


def exemplo_analise_progresso():
    """
    Exemplo de como analisar o progresso da questão através dos arquivos.
    """
    print("\n📈 EXEMPLO: ANÁLISE DE PROGRESSO")
    print("=" * 70)
    
    print("📊 CATEGORIAS DE PROGRESSO RASTREADAS:")
    print("  🔹 Informações básicas: disciplina, tipo_questao, tipo_peca")
    print("  🔹 Configuração: prompts, quesitos_fixos")
    print("  🔹 Geração de conteúdo: texto_apoio, perguntas, padrao_resposta, quesitos_variaveis")
    print("  🔹 Resultado final: questao_final")
    
    print("\n🎯 EVOLUÇÃO TÍPICA DO PROGRESSO:")
    print("  Etapa 1 (carregar_inputs): ~25% - Informações básicas carregadas")
    print("  Etapa 2 (selecionar_prompts): ~45% - Configuração completa")
    print("  Etapa 3 (realizar_pesquisa): ~45% - Contexto adicionado")
    print("  Etapa 4 (gerar_questoes): ~65% - Texto e perguntas criados")
    print("  Etapa 5 (gerar_resposta): ~78% - Padrão de resposta adicionado")
    print("  Etapa 6 (gerar_quesitos): ~89% - Quesitos variáveis criados")
    print("  Etapa 7 (formatar_questao): 100% - Questão final formatada")
    
    print("\n💡 DICAS DE USO:")
    print("  • Use o arquivo legível para acompanhar visualmente o progresso")
    print("  • Use o JSON para análise programática ou debugging")
    print("  • Cada etapa mostra exatamente quais dados foram adicionados")
    print("  • O percentual de conclusão ajuda a identificar onde o fluxo pode falhar")


def main():
    """Função principal que executa todos os exemplos."""
    print("🎯 SISTEMA DE RASTREAMENTO DE ESTADO DO FLUXO")
    print("=" * 80)
    
    # Demonstrar estrutura
    demonstrar_estrutura_arquivos()
    
    # Análise de progresso
    exemplo_analise_progresso()
    
    print("\n📝 EXEMPLOS PRÁTICOS:")
    print("   Para executar os exemplos, descomente as linhas abaixo:")
    print("   # exemplo_tracking_automatico()")
    print("   # exemplo_tracking_customizado()")
    
    # Descomente para executar:
    # exemplo_tracking_automatico()
    # exemplo_tracking_customizado()
    
    print(f"\n🎉 CONCLUSÃO:")
    print("   ✅ Estado completo do fluxo rastreado em cada etapa")
    print("   ✅ Arquivos JSON e legível gerados automaticamente")
    print("   ✅ Progresso por categoria para análise detalhada")
    print("   ✅ Visibilidade total da evolução da questão jurídica")


if __name__ == "__main__":
    main() 