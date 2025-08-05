#!/usr/bin/env python
"""
Teste de validação estrutural da migração CrewAI → LangGraph.
Não depende de imports, apenas verifica estrutura de arquivos.
"""

import sys
import os
from pathlib import Path

def test_files_structure():
    """Testa se a estrutura de arquivos está correta."""
    print("🔍 Testando estrutura de arquivos...")
    
    required_files = [
        "src/subjective_question_generation/__init__.py",
        "src/subjective_question_generation/flow_executor.py",
        "src/subjective_question_generation/models/crew_outputs.py",
        "src/subjective_question_generation/models/flow_models.py",
        "src/subjective_question_generation/models/base.py",
        "src/subjective_question_generation/flow/questao_flow.py",
        "src/subjective_question_generation/flow/flow_manager.py",
        "src/subjective_question_generation/logging/json_logger.py",
        "src/subjective_question_generation/logging/log_manager.py",
        "src/subjective_question_generation/question_config/simple_prompt_selector.py",
        "requirements.txt",
        "Dockerfile",
        "docker-compose.yml",
        "pyproject.toml"
    ]
    
    all_found = True
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} não encontrado")
            all_found = False
    
    return all_found

def test_langgraph_agents_folder():
    """Testa se a pasta langgraph_agents foi criada corretamente."""
    print("🔍 Testando pasta langgraph_agents...")
    
    agents_path = Path("src/subjective_question_generation/langgraph_agents")
    
    if not agents_path.exists():
        print("❌ Pasta langgraph_agents não existe")
        return False
    
    required_agent_files = [
        "__init__.py",
        "question_agent.py",
        "answer_agent.py", 
        "agent_factory.py",
        "state_models.py"
    ]
    
    all_found = True
    for file_name in required_agent_files:
        file_path = agents_path / file_name
        if file_path.exists():
            print(f"✅ langgraph_agents/{file_name}")
        else:
            print(f"❌ langgraph_agents/{file_name} não encontrado")
            all_found = False
    
    return all_found

def test_crews_folder_removed():
    """Testa se a pasta crews foi removida."""
    print("🔍 Testando remoção da pasta crews...")
    
    crews_path = Path("src/subjective_question_generation/crews")
    
    if crews_path.exists():
        print("❌ Pasta crews ainda existe")
        return False
    else:
        print("✅ Pasta crews removida com sucesso")
        return True

def test_requirements_langgraph():
    """Testa se requirements.txt contém dependências LangGraph."""
    print("🔍 Testando dependências LangGraph no requirements.txt...")
    
    try:
        with open("requirements.txt", 'r', encoding='utf-8') as f:
            content = f.read()
        
        langgraph_deps = [
            "langgraph>=0.2.50",
            "langchain>=0.3.0",
            "langchain-core>=0.3.0",
            "langchain-openai>=0.2.0",
            "langchain-community>=0.3.0"
        ]
        
        all_found = True
        for dep in langgraph_deps:
            if dep in content:
                print(f"✅ {dep}")
            else:
                print(f"❌ {dep} não encontrado")
                all_found = False
        
        return all_found
        
    except Exception as e:
        print(f"❌ Erro ao ler requirements.txt: {e}")
        return False

def test_dockerfile_updated():
    """Testa se Dockerfile foi atualizado."""
    print("🔍 Testando Dockerfile atualizado...")
    
    try:
        with open("Dockerfile", 'r', encoding='utf-8') as f:
            content = f.read()
        
        required_lines = [
            "COPY src/ /app/",
            "RUN mkdir -p /app/debug_logs",
            "VOLUME [\"/app/debug_logs\"]",
            "COPY requirements.txt ."
        ]
        
        all_found = True
        for line in required_lines:
            if line in content:
                print(f"✅ {line}")
            else:
                print(f"❌ {line} não encontrado")
                all_found = False
        
        return all_found
        
    except Exception as e:
        print(f"❌ Erro ao ler Dockerfile: {e}")
        return False

def test_flow_executor_content():
    """Testa se flow_executor.py tem o conteúdo correto."""
    print("🔍 Testando conteúdo do flow_executor.py...")
    
    try:
        with open("src/subjective_question_generation/flow_executor.py", 'r', encoding='utf-8') as f:
            content = f.read()
        
        required_functions = [
            "def run_flow(",
            "async def run_flow_async(",
            "def _dict_to_flow_input(",
            "from .models.flow_models import FlowInput, FlowOutput",
            "from .logging.json_logger import JSONFlowLogger"
        ]
        
        all_found = True
        for func in required_functions:
            if func in content:
                print(f"✅ {func}")
            else:
                print(f"❌ {func} não encontrado")
                all_found = False
        
        return all_found
        
    except Exception as e:
        print(f"❌ Erro ao ler flow_executor.py: {e}")
        return False

def test_main_init_updated():
    """Testa se __init__.py principal foi atualizado."""
    print("🔍 Testando __init__.py principal...")
    
    try:
        with open("src/subjective_question_generation/__init__.py", 'r', encoding='utf-8') as f:
            content = f.read()
        
        required_imports = [
            "from .langgraph_agents import QuestionAgent, AnswerAgent, LangGraphAgentFactory",
            "from .flow_executor import run_flow, run_flow_async",
            "'QuestionAgent'",
            "'AnswerAgent'",
            "'LangGraphAgentFactory'",
            "'run_flow'",
            "'run_flow_async'"
        ]
        
        all_found = True
        for import_line in required_imports:
            if import_line in content:
                print(f"✅ {import_line}")
            else:
                print(f"❌ {import_line} não encontrado")
                all_found = False
        
        return all_found
        
    except Exception as e:
        print(f"❌ Erro ao ler __init__.py principal: {e}")
        return False

def test_api_updated():
    """Testa se api.py foi atualizado para usar run_flow."""
    print("🔍 Testando api.py atualizado...")
    
    try:
        with open("src/subjective_question_generation/api.py", 'r', encoding='utf-8') as f:
            content = f.read()
        
        required_changes = [
            "from .flow_executor import run_flow, run_flow_async",
            "run_flow_async(payload_dict)"
        ]
        
        all_found = True
        for change in required_changes:
            if change in content:
                print(f"✅ {change}")
            else:
                print(f"❌ {change} não encontrado")
                all_found = False
        
        return all_found
        
    except Exception as e:
        print(f"❌ Erro ao ler api.py: {e}")
        return False

def test_debug_logs_folder():
    """Testa se pasta debug_logs existe."""
    print("🔍 Testando pasta debug_logs...")
    
    debug_logs_path = Path("debug_logs")
    
    if debug_logs_path.exists():
        print("✅ Pasta debug_logs existe")
        return True
    else:
        print("❌ Pasta debug_logs não existe")
        return False

def main():
    """Executa todos os testes estruturais."""
    print("🎯 VALIDAÇÃO ESTRUTURAL DA MIGRAÇÃO")
    print("=" * 50)
    
    tests = [
        ("Estrutura de arquivos", test_files_structure),
        ("Pasta langgraph_agents", test_langgraph_agents_folder),
        ("Pasta crews removida", test_crews_folder_removed),
        ("Dependências LangGraph", test_requirements_langgraph),
        ("Dockerfile atualizado", test_dockerfile_updated),
        ("Conteúdo flow_executor", test_flow_executor_content),
        ("__init__.py principal", test_main_init_updated),
        ("API atualizada", test_api_updated),
        ("Pasta debug_logs", test_debug_logs_folder),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n📋 {test_name}:")
        try:
            result = test_func()
            results.append(result)
        except Exception as e:
            print(f"❌ ERRO no teste '{test_name}': {e}")
            results.append(False)
        print("-" * 40)
    
    # Resultado final
    passed = sum(results)
    total = len(results)
    
    print(f"\n📊 RESULTADO FINAL:")
    print(f"   Validações aprovadas: {passed}/{total}")
    
    if passed == total:
        print("🎉 ESTRUTURA DA MIGRAÇÃO VALIDADA COM SUCESSO!")
        print("✅ Todos os arquivos estão no lugar correto")
        print("✅ Todas as modificações foram implementadas")
        print("✅ Sistema preparado para execução")
        return True
    else:
        print("❌ ESTRUTURA DA MIGRAÇÃO POSSUI PROBLEMAS")
        print("⚠️ Algumas validações falharam, revisar implementação")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 