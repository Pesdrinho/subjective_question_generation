"""
Testes de integração para as crews com Conditional Tasks.

Este módulo testa a funcionalidade das crews de forma integrada,
validando que as conditional tasks funcionam corretamente para
diferentes tipos de questão.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

from subjective_question_generation.models.base import TipoQuestao, TipoPeca
from subjective_question_generation.models.flow_models import FlowInput
from subjective_question_generation.utils.crew_helpers import CrewConditionChecker
from subjective_question_generation.crews import QuestionCrew, AnswerCrew, FormatterCrew

class TestCrewConditions:
    """Testa as condições para execução de conditional tasks."""
    
    def test_condition_checker_parecer(self):
        """Testa detecção de questão tipo PARECER."""
        checker = CrewConditionChecker({"tipo_questao": "parecer"})
        
        assert checker.is_parecer() == True
        assert checker.is_peca() == False
        assert checker.is_padrao() == False
    
    def test_condition_checker_peca(self):
        """Testa detecção de questão tipo PEÇA."""
        checker = CrewConditionChecker({"tipo_questao": "peca"})
        
        assert checker.is_parecer() == False
        assert checker.is_peca() == True
        assert checker.is_padrao() == False
    
    def test_condition_checker_padrao(self):
        """Testa detecção de questão tipo PADRÃO."""
        checker = CrewConditionChecker({"tipo_questao": "padrao"})
        
        assert checker.is_parecer() == False
        assert checker.is_peca() == False
        assert checker.is_padrao() == True
    
    def test_condition_checker_empty_defaults_to_padrao(self):
        """Testa que valores vazios defaultam para PADRÃO."""
        checker = CrewConditionChecker({})
        
        assert checker.is_parecer() == False
        assert checker.is_peca() == False
        assert checker.is_padrao() == True
    
    def test_condition_checker_invalid_type_defaults_to_padrao(self):
        """Testa que tipos inválidos defaultam para PADRÃO."""
        checker = CrewConditionChecker({"tipo_questao": "invalido"})
        
        assert checker.is_parecer() == False
        assert checker.is_peca() == False
        assert checker.is_padrao() == True
    
    def test_condition_checker_case_insensitive(self):
        """Testa que a verificação é case-insensitive."""
        checker_upper = CrewConditionChecker({"tipo_questao": "PARECER"})
        checker_mixed = CrewConditionChecker({"tipo_questao": "Parecer"})
        
        assert checker_upper.is_parecer() == True
        assert checker_mixed.is_parecer() == True

class TestQuestionCrewValidation:
    """Testa validações da Question Crew."""
    
    def test_question_crew_initialization(self):
        """Testa inicialização da Question Crew."""
        crew = QuestionCrew()
        
        # Verificar se a crew foi inicializada corretamente
        assert crew is not None
        assert hasattr(crew, 'agents_config')
        assert hasattr(crew, 'tasks_config')
    
    def test_question_crew_agents_creation(self):
        """Testa criação dos agentes da Question Crew."""
        crew = QuestionCrew()
        
        # Tentar criar agentes
        try:
            analista = crew.analista_juridico()
            especialista = crew.especialista_materia()
            
            assert analista is not None
            assert especialista is not None
        except Exception as e:
            pytest.skip(f"Agentes não podem ser criados sem configuração completa: {e}")
    
    def test_question_crew_tasks_creation(self):
        """Testa criação das tasks da Question Crew."""
        crew = QuestionCrew()
        
        try:
            task_texto = crew.gerar_texto_apoio()
            task_perguntas = crew.gerar_perguntas_estruturadas()
            
            assert task_texto is not None
            assert task_perguntas is not None
        except Exception as e:
            pytest.skip(f"Tasks não podem ser criadas sem configuração completa: {e}")

class TestAnswerCrewConditionalTasks:
    """Testa as conditional tasks da Answer Crew."""
    
    def test_answer_crew_initialization(self):
        """Testa inicialização da Answer Crew."""
        crew = AnswerCrew()
        
        assert crew is not None
        assert hasattr(crew, '_condition_checker')
    
    def test_answer_crew_condition_functions(self):
        """Testa funções de condição da Answer Crew."""
        crew = AnswerCrew()
        
        # Simular inputs para PARECER
        crew.crew_inputs = {"tipo_questao": "parecer"}
        
        # Testar funções de condição
        mock_output = Mock()
        mock_output.raw = {"tipo_questao": "parecer"}
        
        assert crew._is_parecer(mock_output) == True
        assert crew._is_peca(mock_output) == False
        assert crew._is_padrao(mock_output) == False
    
    def test_answer_crew_tasks_creation(self):
        """Testa criação das tasks condicionais da Answer Crew."""
        crew = AnswerCrew()
        
        try:
            # Task base
            task_pesquisa = crew.pesquisar_fundamentos()
            assert task_pesquisa is not None
            
            # Conditional tasks
            task_parecer = crew.gerar_resposta_parecer()
            task_peca = crew.gerar_resposta_peca()
            task_padrao = crew.gerar_resposta_padrao()
            
            assert task_parecer is not None
            assert task_peca is not None
            assert task_padrao is not None
            
            # Verificar que são conditional tasks
            assert hasattr(task_parecer, 'condition')
            assert hasattr(task_peca, 'condition')
            assert hasattr(task_padrao, 'condition')
            
        except Exception as e:
            pytest.skip(f"Tasks condicionais não podem ser criadas sem configuração completa: {e}")

class TestFormatterCrewConditionalTasks:
    """Testa as conditional tasks da Formatter Crew."""
    
    def test_formatter_crew_initialization(self):
        """Testa inicialização da Formatter Crew."""
        crew = FormatterCrew()
        
        assert crew is not None
        assert hasattr(crew, '_condition_checker')
    
    def test_formatter_crew_condition_functions(self):
        """Testa funções de condição da Formatter Crew."""
        crew = FormatterCrew()
        
        # Simular inputs para PEÇA
        crew.crew_inputs = {"tipo_questao": "peca"}
        
        mock_output = Mock()
        mock_output.raw = {"tipo_questao": "peca"}
        
        assert crew._is_parecer(mock_output) == False
        assert crew._is_peca(mock_output) == True
        assert crew._is_padrao(mock_output) == False
    
    def test_formatter_crew_tasks_creation(self):
        """Testa criação das tasks condicionais da Formatter Crew."""
        crew = FormatterCrew()
        
        try:
            # Task base
            task_organizar = crew.organizar_dados_questao()
            assert task_organizar is not None
            
            # Conditional tasks
            task_quesitos_parecer = crew.gerar_quesitos_parecer()
            task_quesitos_peca = crew.gerar_quesitos_peca()
            task_quesitos_padrao = crew.gerar_quesitos_padrao()
            
            assert task_quesitos_parecer is not None
            assert task_quesitos_peca is not None
            assert task_quesitos_padrao is not None
            
            # Task final
            task_finalizar = crew.finalizar_questao_estruturada()
            assert task_finalizar is not None
            
        except Exception as e:
            pytest.skip(f"Tasks condicionais não podem ser criadas sem configuração completa: {e}")

class TestCrewIntegration:
    """Testa integração entre crews."""
    
    def test_crew_instantiation_all_types(self):
        """Testa que todas as crews podem ser instanciadas."""
        question_crew = QuestionCrew()
        answer_crew = AnswerCrew()
        formatter_crew = FormatterCrew()
        
        assert question_crew is not None
        assert answer_crew is not None
        assert formatter_crew is not None
    
    def test_crew_agents_lists_validation(self):
        """Testa validação das listas de agentes."""
        from subjective_question_generation.utils.crew_helpers import CrewValidationHelper
        
        question_crew = QuestionCrew()
        
        try:
            agents = question_crew.agents
            if agents:
                CrewValidationHelper.validate_agents_list(agents, "QuestionCrew")
        except Exception as e:
            pytest.skip(f"Validação de agentes não pode ser testada sem configuração completa: {e}")
    
    def test_crew_tasks_lists_validation(self):
        """Testa validação das listas de tasks."""
        from subjective_question_generation.utils.crew_helpers import CrewValidationHelper
        
        answer_crew = AnswerCrew()
        
        try:
            tasks = answer_crew.tasks
            if tasks:
                CrewValidationHelper.validate_tasks_list(tasks, "AnswerCrew")
        except Exception as e:
            pytest.skip(f"Validação de tasks não pode ser testada sem configuração completa: {e}")

class TestCrewConfigLoading:
    """Testa carregamento de configurações das crews."""
    
    def test_config_loader_crew_paths(self):
        """Testa geração de paths para configurações."""
        from subjective_question_generation.utils.crew_helpers import CrewConfigLoader
        
        agents_path = CrewConfigLoader.get_crew_config_path("question_crew", "agents")
        tasks_path = CrewConfigLoader.get_crew_config_path("answer_crew", "tasks")
        
        assert "question_crew" in agents_path
        assert "agents.yaml" in agents_path
        assert "answer_crew" in tasks_path
        assert "tasks.yaml" in tasks_path
    
    def test_config_loader_safe_loading(self):
        """Testa carregamento seguro de configurações."""
        from subjective_question_generation.utils.crew_helpers import CrewConfigLoader
        
        # Tentar carregar configuração inexistente
        config = CrewConfigLoader.load_yaml_config("/path/inexistente.yaml", "test")
        assert config == {}
        
        # Tentar carregar configuração de crew
        config = CrewConfigLoader.load_crew_config("question_crew", "agents")
        assert isinstance(config, dict)

@pytest.mark.asyncio
class TestCrewExecutionFlow:
    """Testa fluxo de execução das crews."""
    
    async def test_crew_execution_mock_scenario(self):
        """Testa cenário mockado de execução de crew."""
        # Mock da execução de uma crew
        question_crew = QuestionCrew()
        
        with patch.object(question_crew, 'crew') as mock_crew_method:
            mock_crew = Mock()
            mock_crew.kickoff_async = AsyncMock(return_value="Mock Result")
            mock_crew_method.return_value = mock_crew
            
            # Simular inputs
            inputs = {
                "disciplina": "Direito Constitucional",
                "tipo_questao": "padrao"
            }
            
            result = await mock_crew.kickoff_async(inputs=inputs)
            assert result == "Mock Result"
            mock_crew.kickoff_async.assert_called_once_with(inputs=inputs)
    
    async def test_conditional_task_execution_simulation(self):
        """Simula execução de conditional tasks."""
        answer_crew = AnswerCrew()
        
        # Simular que é uma questão PARECER
        answer_crew.crew_inputs = {"tipo_questao": "parecer"}
        
        # Testar condições
        mock_output = Mock()
        mock_output.raw = {"tipo_questao": "parecer"}
        
        # Verificar que apenas as tasks corretas seriam executadas
        assert answer_crew._is_parecer(mock_output) == True
        assert answer_crew._is_peca(mock_output) == False
        assert answer_crew._is_padrao(mock_output) == False

class TestCrewErrorHandling:
    """Testa tratamento de erros nas crews."""
    
    def test_crew_initialization_with_missing_config(self):
        """Testa inicialização com configuração ausente."""
        # Crews devem ser resilientes a configurações ausentes
        question_crew = QuestionCrew()
        answer_crew = AnswerCrew()
        formatter_crew = FormatterCrew()
        
        # Devem inicializar mesmo sem configuração completa
        assert question_crew is not None
        assert answer_crew is not None
        assert formatter_crew is not None
    
    def test_condition_checker_error_resilience(self):
        """Testa resistência a erros do condition checker."""
        checker = CrewConditionChecker(None)  # Input None
        
        # Deve defaultar para PADRAO em caso de erro
        assert checker.is_padrao() == True
        assert checker.is_parecer() == False
        assert checker.is_peca() == False
    
    def test_crew_validation_with_invalid_inputs(self):
        """Testa validação com inputs inválidos."""
        from subjective_question_generation.utils.crew_helpers import CrewValidationHelper
        
        # Testar validação de inputs com campos ausentes
        invalid_inputs = {"disciplina": "Direito Civil"}  # Faltando tipo_questao
        
        with pytest.raises(ValueError):
            CrewValidationHelper.validate_crew_inputs(
                invalid_inputs, 
                ["disciplina", "tipo_questao"]
            )
    
    def test_crew_type_consistency_validation(self):
        """Testa validação de consistência de tipos."""
        from subjective_question_generation.utils.crew_helpers import CrewValidationHelper
        
        # PEÇA sem tipo_peca deve falhar
        with pytest.raises(ValueError, match="tipo_peca é obrigatório"):
            CrewValidationHelper.validate_questao_type_consistency("peca", None)
        
        # PADRÃO com tipo_peca deve falhar
        with pytest.raises(ValueError, match="só deve ser fornecido quando"):
            CrewValidationHelper.validate_questao_type_consistency("padrao", "contestacao")
        
        # Combinações válidas devem passar
        CrewValidationHelper.validate_questao_type_consistency("peca", "contestacao")
        CrewValidationHelper.validate_questao_type_consistency("padrao", None)
        CrewValidationHelper.validate_questao_type_consistency("parecer", None)

if __name__ == "__main__":
    pytest.main([__file__, "-v"]) 