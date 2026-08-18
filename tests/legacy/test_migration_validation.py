"""
Script completo para validar migração CrewAI → LangGraph.
DEVE ser executado após cada fase para verificar integridade.
"""

import sys
import traceback
from pathlib import Path

# Adicionar src ao path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_imports():
    """Testa se todos os imports estão funcionando."""
    print("🔍 Testando imports...")
    
    try:
        from subjective_question_generation.flow_executor import run_flow
        from subjective_question_generation.models import FlowInput, FlowOutput
        from subjective_question_generation.models.base import TipoQuestao, TipoPeca
        from subjective_question_generation.langgraph_agents import QuestionAgent, AnswerAgent
        from subjective_question_generation.question_config.simple_prompt_selector import simple_prompt_selector
        print("✅ Todos os imports funcionando")
        assert True
    except Exception as e:
        print(f"❌ Erro nos imports: {e}")
        traceback.print_exc()
        assert False, 'verificação falhou'

def test_models_preservation():
    """Testa se modelos Pydantic foram preservados."""
    print("🔍 Testando preservação de modelos...")
    
    try:
        from subjective_question_generation.models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput
        from subjective_question_generation.models.base import TipoQuestao, TipoPeca
        
        # Testar criação de modelos
        tipo_questao = TipoQuestao.PADRAO
        tipo_peca = TipoPeca.CONTESTACAO
        
        question_output = QuestionCrewOutput(
            disciplina="Direito Civil",
            texto_apoio="Teste",
            tipo_texto_apoio="teste",
            perguntas=["Pergunta teste"],
            topicos_avaliacao=[]
        )
        
        answer_output = AnswerCrewOutput(
            padrao_resposta="Resposta teste"
        )
        
        print(f"✅ Modelos preservados: {type(question_output).__name__}, {type(answer_output).__name__}")
        assert True
    except Exception as e:
        print(f"❌ Erro na preservação de modelos: {e}")
        traceback.print_exc()
        assert False, 'verificação falhou'

def test_question_config_preservation():
    """Testa se sistema question_config foi preservado."""
    print("🔍 Testando preservação do question_config...")
    
    try:
        from subjective_question_generation.question_config.simple_prompt_selector import simple_prompt_selector
        from subjective_question_generation.models.base import TipoQuestao, TipoPeca
        
        # Testar seleção de prompts
        prompts = simple_prompt_selector.obter_prompts_para_crews(
            tipo_questao=TipoQuestao.PADRAO,
            tipo_peca=None
        )
        
        assert 'question_crew_prompt' in prompts
        assert 'answer_crew_prompt' in prompts
        
        print("✅ Sistema question_config preservado")
        assert True
    except Exception as e:
        print(f"❌ Erro na preservação do question_config: {e}")
        traceback.print_exc()
        assert False, 'verificação falhou'

def test_run_flow_function():
    """Testa função run_flow com execução real."""
    print("🔍 Testando função run_flow...")
    
    try:
        from subjective_question_generation.flow_executor import run_flow
        from subjective_question_generation.models import FlowInput
        from subjective_question_generation.models.base import TipoQuestao
        
        # Input de teste
        flow_input = FlowInput(
            disciplina="Direito Constitucional",
            tipo_questao=TipoQuestao.PADRAO,
            numero_perguntas=1
        )
        
        print("   Executando run_flow com input de teste...")
        resultado = run_flow(flow_input)
        
        # Validações
        assert hasattr(resultado, 'status'), "FlowOutput deve ter atributo 'status'"
        assert hasattr(resultado, 'questao_gerada'), "FlowOutput deve ter atributo 'questao_gerada'"
        assert hasattr(resultado, 'tempo_execucao'), "FlowOutput deve ter atributo 'tempo_execucao'"
        
        print(f"✅ run_flow funcionando - Status: {resultado.status}")
        assert True
    except Exception as e:
        print(f"❌ Erro na função run_flow: {e}")
        traceback.print_exc()
        assert False, 'verificação falhou'

def test_logging_system():
    """Testa sistema de logging JSON."""
    print("🔍 Testando sistema de logging...")
    
    try:
        from subjective_question_generation.logging.json_logger import JSONFlowLogger
        import os
        
        # Testar criação de logger
        logger = JSONFlowLogger("test_component")
        logger.log_step("test_step", "Mensagem de teste", {"key": "value"})
        
        # Verificar se arquivo foi criado
        log_files = list(Path("debug_logs").glob("*.json"))
        assert len(log_files) > 0, "Arquivo de log deve ser criado"
        
        print(f"✅ Sistema de logging funcionando - {len(log_files)} arquivos de log")
        assert True
    except Exception as e:
        print(f"❌ Erro no sistema de logging: {e}")
        traceback.print_exc()
        assert False, 'verificação falhou'

def test_crewai_flows_interface():
    """Testa se interface CrewAI Flows foi preservada."""
    print("🔍 Testando interface CrewAI Flows...")
    
    try:
        from subjective_question_generation.flow.questao_flow import QuestaoFlow
        from subjective_question_generation.logging.flow_logger import FlowLogger
        
        # Testar criação do flow
        logger = FlowLogger("test_flow")
        flow = QuestaoFlow(logger=logger)
        
        # Verificar se tem métodos de Flow
        assert hasattr(flow, 'kickoff'), "QuestaoFlow deve ter método kickoff"
        assert hasattr(flow, 'inicializar_fluxo'), "QuestaoFlow deve ter método inicializar_fluxo"
        assert hasattr(flow, 'executar_question_crew'), "QuestaoFlow deve ter método executar_question_crew"
        assert hasattr(flow, 'executar_answer_crew'), "QuestaoFlow deve ter método executar_answer_crew"
        
        print("✅ Interface CrewAI Flows preservada")
        assert True
    except Exception as e:
        print(f"❌ Erro na interface CrewAI Flows: {e}")
        traceback.print_exc()
        assert False, 'verificação falhou'

def test_langgraph_agents_structure():
    """Testa se estrutura dos agentes LangGraph está correta."""
    print("🔍 Testando estrutura dos agentes LangGraph...")
    
    try:
        from subjective_question_generation.langgraph_agents import (
            QuestionAgent, AnswerAgent, LangGraphAgentFactory
        )
        
        # Testar criação dos agentes
        question_agent = QuestionAgent()
        answer_agent = AnswerAgent()
        
        # Testar factory
        workflow = LangGraphAgentFactory.create_question_generation_workflow()
        
        print("✅ Estrutura LangGraph Agents funcionando")
        assert True
    except Exception as e:
        print(f"❌ Erro na estrutura LangGraph Agents: {e}")
        traceback.print_exc()
        assert False, 'verificação falhou'

def test_flow_executor_integration():
    """Testa integração do flow_executor com outros componentes."""
    print("🔍 Testando integração do flow_executor...")
    
    try:
        from subjective_question_generation.flow_executor import run_flow, run_flow_async
        from subjective_question_generation.models.flow_models import FlowInput
        from subjective_question_generation.models.base import TipoQuestao
        
        # Testar conversão dict → FlowInput
        payload_dict = {
            "disciplina": "Direito Penal",
            "tipo_questao": "padrao",
            "numero_perguntas": 1
        }
        
        resultado = run_flow(payload_dict)
        
        # Verificar se conversão funcionou
        assert hasattr(resultado, 'status'), "Deve retornar FlowOutput válido"
        
        print("✅ Integração flow_executor funcionando")
        assert True
    except Exception as e:
        print(f"❌ Erro na integração flow_executor: {e}")
        traceback.print_exc()
        assert False, 'verificação falhou'

def main():
    """Executa todos os testes de validação."""
    print("🎯 INICIANDO VALIDAÇÃO COMPLETA DA MIGRAÇÃO")
    print("=" * 60)
    
    tests = [
        test_imports,
        test_models_preservation,
        test_question_config_preservation,
        test_logging_system,
        test_crewai_flows_interface,
        test_langgraph_agents_structure,
        test_flow_executor_integration,
        test_run_flow_function
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
            print("-" * 40)
        except Exception as e:
            print(f"❌ ERRO CRÍTICO no teste {test.__name__}: {e}")
            results.append(False)
            print("-" * 40)
    
    # Resumo final
    passed = sum(results)
    total = len(results)
    
    print("📊 RESULTADO FINAL:")
    print(f"   Testes aprovados: {passed}/{total}")
    
    if passed == total:
        print("🎉 MIGRAÇÃO VALIDADA COM SUCESSO!")
        assert True
    else:
        print("❌ MIGRAÇÃO POSSUI PROBLEMAS - REVISAR")
        assert False, 'verificação falhou'

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 