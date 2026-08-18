#!/usr/bin/env python3
"""
Script para testar todas as importações e identificar problemas.

Este script verifica se todas as dependências estão funcionando
corretamente antes da execução principal.
"""

import sys
from pathlib import Path

# Adicionar src ao path
current_dir = Path(__file__).parent
src_dir = current_dir / "src"
sys.path.insert(0, str(src_dir))

def test_basic_imports():
    """Testa importações básicas."""
    print("🔍 Testando importações básicas...")
    
    try:
        import crewai
        print("  ✅ crewai")
    except ImportError as e:
        print(f"  ❌ crewai: {e}")
        assert False, 'verificação falhou'
    
    try:
        from crewai import LLM, Agent, Crew, Process, Task
        print("  ✅ crewai.core")
    except ImportError as e:
        print(f"  ❌ crewai.core: {e}")
        assert False, 'verificação falhou'
    
    try:
        from crewai.tools import BaseTool
        print("  ✅ crewai.tools.BaseTool")
    except ImportError as e:
        print(f"  ❌ crewai.tools.BaseTool: {e}")
        assert False, 'verificação falhou'
    
    try:
        from crewai.flow import Flow, listen, start
        print("  ✅ crewai.flow")
    except ImportError as e:
        print(f"  ❌ crewai.flow: {e}")
        assert False, 'verificação falhou'
    
    assert True

def test_project_imports():
    """Testa importações do projeto."""
    print("\n🔍 Testando importações do projeto...")
    
    try:
        from src.subjective_question_generation.models.base import QuesitoCriterio
        print("  ✅ models.base")
    except ImportError as e:
        print(f"  ❌ models.base: {e}")
        assert False, 'verificação falhou'
    
    try:
        from src.subjective_question_generation.models.flow_models import FlowState
        print("  ✅ models.flow_models")
    except ImportError as e:
        print(f"  ❌ models.flow_models: {e}")
        assert False, 'verificação falhou'
    
    try:
        from src.subjective_question_generation.logging import FlowLogger
        print("  ✅ logging")
    except ImportError as e:
        print(f"  ❌ logging: {e}")
        assert False, 'verificação falhou'
    
    try:
        from src.subjective_question_generation.utils.llms import gpt4o_mini
        print("  ✅ llms")
    except ImportError as e:
        print(f"  ❌ llms: {e}")
        assert False, 'verificação falhou'
    
    assert True

def test_tools_imports():
    """Testa importações das ferramentas."""
    print("\n🔍 Testando importações das ferramentas...")
    
    try:
        from src.subjective_question_generation.tools import get_tools_status, print_tools_status
        print("  ✅ tools.__init__")
        
        # Mostrar status das ferramentas
        status = get_tools_status()
        for tool, available in status.items():
            status_icon = "✅" if available else "⚠️"
            print(f"    {status_icon} {tool}")
            
    except ImportError as e:
        print(f"  ❌ tools: {e}")
        assert False, 'verificação falhou'
    
    assert True

def test_crews_imports():
    """Testa importações das crews."""
    print("\n🔍 Testando importações das crews...")
    
    try:
        from src.subjective_question_generation.crews.question_crew.question_crew import (
            QuestionCrew,
        )
        print("  ✅ QuestionCrew")
    except ImportError as e:
        print(f"  ❌ QuestionCrew: {e}")
        assert False, 'verificação falhou'
    
    try:
        from src.subjective_question_generation.crews.answer_crew.answer_crew import AnswerCrew
        print("  ✅ AnswerCrew")
    except ImportError as e:
        print(f"  ❌ AnswerCrew: {e}")
        assert False, 'verificação falhou'
    
    # FormatterCrew REMOVIDA - substituída por formatação determinística
    print("  ✅ FormatterCrew: REMOVIDA (formatação determinística)")
    
    assert True

def test_flow_imports():
    """Testa importações do flow."""
    print("\n🔍 Testando importações do flow...")
    
    try:
        from src.subjective_question_generation.flow import FlowManager, QuestaoFlow
        print("  ✅ flow")
    except ImportError as e:
        print(f"  ❌ flow: {e}")
        assert False, 'verificação falhou'
    
    assert True

def test_main_imports():
    """Testa importações principais."""
    print("\n🔍 Testando importações principais...")
    
    # REMOVIDO: main_refatorado.py não existe mais no projeto
    # try:
    #     from subjective_question_generation.main_refatorado import executar_sistema
    #     print("  ✅ main_refatorado")
    # except ImportError as e:
    #     print(f"  ❌ main_refatorado: {e}")
    #     return False
    
    assert True

def main():
    """Executa todos os testes de importação."""
    print("=" * 60)
    print("🧪 TESTE DE IMPORTAÇÕES - Sistema de Questões Jurídicas")
    print("=" * 60)
    
    tests = [
        test_basic_imports,
        test_project_imports,
        test_tools_imports,
        test_crews_imports,
        test_flow_imports,
        test_main_imports
    ]
    
    passed = 0
    failed = 0
    
    for test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  💥 Erro inesperado: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    print("📊 RESULTADO FINAL:")
    print(f"  ✅ Testes passaram: {passed}")
    print(f"  ❌ Testes falharam: {failed}")
    
    if failed == 0:
        print("\n🎉 Todas as importações estão funcionando corretamente!")
        assert True
    else:
        print("\n⚠️ Alguns problemas de importação foram encontrados.")
        print("   Verifique as dependências e instale os pacotes necessários.")
        assert False, 'verificação falhou'

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 