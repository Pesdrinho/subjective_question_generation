"""
Integration tests for LangGraph workflow execution.

Tests the complete flow from FlowInput to FlowOutput, verifying
state transitions, data flow, and integration points.
"""

import pytest
import json
import time
from unittest.mock import Mock, patch, MagicMock
from typing import Dict, Any
from datetime import datetime

# Test imports
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.subjective_question_generation.flow_executor import run_flow
from src.subjective_question_generation.flow.questao_flow import QuestaoFlow
from src.subjective_question_generation.flow.flow_manager import FlowManager
from src.subjective_question_generation.langgraph_agents.agent_factory import LangGraphAgentFactory
from src.subjective_question_generation.models.flow_models import FlowInput, FlowOutput
from src.subjective_question_generation.models.base import TipoQuestao, TipoPeca
from src.subjective_question_generation.models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput
from src.subjective_question_generation.logging.json_logger import JSONFlowLogger

# ===================================================================================================== #
#                                           FIXTURES                                                   #
# ===================================================================================================== #

@pytest.fixture
def sample_flow_input():
    """Sample FlowInput for testing."""
    return FlowInput(
        disciplina="Direito Civil",
        tipo_questao=TipoQuestao.PADRAO,
        numero_perguntas=2,
        environment="test"
    )

@pytest.fixture
def sample_flow_input_peca():
    """Sample FlowInput for legal document generation."""
    return FlowInput(
        disciplina="Direito Processual Civil",
        tipo_questao=TipoQuestao.PECA,
        tipo_peca=TipoPeca.PETICAO_INICIAL,
        numero_perguntas=3,
        environment="test"
    )

@pytest.fixture
def mock_question_response():
    """Mock successful question generation response."""
    return {
        "disciplina": "Direito Civil",
        "texto_apoio": "Maria celebrou contrato de compra e venda de imóvel urbano com João, pelo valor de R$ 500.000,00. O contrato estabelecia que o pagamento seria realizado da seguinte forma: R$ 100.000,00 de entrada e o restante financiado junto ao banco. Durante a tramitação do financiamento, foram identificadas restrições no Cartório de Registro de Imóveis que impedem a transferência da propriedade. João alega desconhecimento das restrições e se recusa a devolver a entrada paga por Maria, argumentando que ela deve aguardar a resolução das pendências.",
        "tipo_texto_apoio": "situação hipotética",
        "perguntas": [
            "Analise os vícios do consentimento e seus efeitos na validade do contrato de compra e venda apresentado.",
            "Examine as alternativas jurídicas disponíveis para Maria diante do inadimplemento de João."
        ],
        "topicos_avaliacao": [
            {
                "topico_principal": "Contratos",
                "subtopicos": ["Compra e venda", "Vícios do consentimento", "Inadimplemento"],
                "relevancia": "alta"
            }
        ]
    }

@pytest.fixture
def mock_answer_response():
    """Mock successful answer generation response."""
    return {
        "padrao_resposta": "RESPOSTA ESPERADA:\n\n1. VÍCIOS DO CONSENTIMENTO:\n\nO contrato apresenta elementos que podem configurar vício do consentimento, especificamente erro ou dolo por omissão. João tinha o dever de informar sobre as restrições no imóvel (art. 147, CC). A omissão dessas informações essenciais pode caracterizar dolo por omissão, viciando o consentimento de Maria.\n\n2. EFEITOS NA VALIDADE:\n\nPresente o vício, o contrato é anulável (art. 171, II, CC), conferindo a Maria o direito de pleitear a anulação no prazo decadencial de 4 anos (art. 178, II, CC).\n\n3. ALTERNATIVAS PARA MARIA:\n\na) Ação anulatória do contrato com restituição integral dos valores pagos\nb) Ação de perdas e danos pelo inadimplemento\nc) Exceção de contrato não cumprido para suspender suas obrigações\nd) Resolução do contrato por impossibilidade superveniente de cumprimento"
    }

# ===================================================================================================== #
#                                      WORKFLOW INTEGRATION TESTS                                      #
# ===================================================================================================== #

@pytest.mark.integration
class TestLangGraphWorkflowIntegration:
    """Integration tests for complete LangGraph workflow execution."""
    
    @patch('src.subjective_question_generation.utils.llms.gemini_flash')
    @patch('src.subjective_question_generation.utils.llms.gpt4o_mini')
    @patch('src.subjective_question_generation.langgraph_agents.question_agent.simple_prompt_selector')
    def test_complete_workflow_execution_success(self, mock_prompt_selector, mock_answer_llm, 
                                                mock_question_llm, sample_flow_input, 
                                                mock_question_response, mock_answer_response):
        """Test complete workflow execution from FlowInput to FlowOutput."""
        # Setup prompt selector mock
        mock_prompt_selector.obter_prompts_para_crews.return_value = {
            "question_crew_prompt": "Test question prompt",
            "answer_crew_prompt": "Test answer prompt"
        }
        
        # Setup question LLM mock
        question_mock_response = Mock()
        question_mock_response.content = f"```json\n{json.dumps(mock_question_response)}\n```"
        mock_question_llm_with_tools = Mock()
        mock_question_llm_with_tools.invoke.return_value = question_mock_response
        mock_question_llm.bind_tools.return_value = mock_question_llm_with_tools
        
        # Setup answer LLM mock
        answer_mock_response = Mock()
        answer_mock_response.content = f"```json\n{json.dumps(mock_answer_response)}\n```"
        mock_answer_llm_with_tools = Mock()
        mock_answer_llm_with_tools.invoke.return_value = answer_mock_response
        mock_answer_llm.bind_tools.return_value = mock_answer_llm_with_tools
        
        # Execute workflow
        result = run_flow(sample_flow_input)
        
        # Verify result structure
        assert isinstance(result, FlowOutput)
        assert result.status == "sucesso"
        assert result.questao_gerada is not None
        assert result.tempo_execucao > 0
        
        # Verify question generation
        questao = result.questao_gerada
        assert "disciplina" in questao
        assert "texto_apoio" in questao
        assert "perguntas" in questao
        assert "padrao_resposta" in questao
        
        # Verify data consistency
        assert questao["disciplina"] == sample_flow_input.disciplina
        assert len(questao["perguntas"]) == sample_flow_input.numero_perguntas
    
    @patch('src.subjective_question_generation.utils.llms.gemini_flash')
    @patch('src.subjective_question_generation.utils.llms.gpt4o_mini')
    @patch('src.subjective_question_generation.langgraph_agents.question_agent.simple_prompt_selector')
    def test_workflow_with_peca_type(self, mock_prompt_selector, mock_answer_llm, 
                                   mock_question_llm, sample_flow_input_peca,
                                   mock_question_response, mock_answer_response):
        """Test workflow execution with legal document (peça) type."""
        # Setup mocks similar to previous test
        mock_prompt_selector.obter_prompts_para_crews.return_value = {
            "question_crew_prompt": "Test question prompt for peça",
            "answer_crew_prompt": "Test answer prompt for peça"
        }
        
        # Modify mock responses for peça context
        peca_question_response = mock_question_response.copy()
        peca_question_response["tipo_texto_apoio"] = "peça processual"
        
        question_mock_response = Mock()
        question_mock_response.content = f"```json\n{json.dumps(peca_question_response)}\n```"
        mock_question_llm_with_tools = Mock()
        mock_question_llm_with_tools.invoke.return_value = question_mock_response
        mock_question_llm.bind_tools.return_value = mock_question_llm_with_tools
        
        answer_mock_response = Mock()
        answer_mock_response.content = f"```json\n{json.dumps(mock_answer_response)}\n```"
        mock_answer_llm_with_tools = Mock()
        mock_answer_llm_with_tools.invoke.return_value = answer_mock_response
        mock_answer_llm.bind_tools.return_value = mock_answer_llm_with_tools
        
        # Execute workflow
        result = run_flow(sample_flow_input_peca)
        
        # Verify peça-specific results
        assert isinstance(result, FlowOutput)
        assert result.status == "sucesso"
        questao = result.questao_gerada
        assert questao["disciplina"] == "Direito Processual Civil"
        assert len(questao["perguntas"]) == 3
    
    def test_workflow_dict_input_conversion(self, mock_question_response, mock_answer_response):
        """Test workflow execution with dictionary input instead of FlowInput object."""
        with patch('src.subjective_question_generation.utils.llms.gemini_flash') as mock_question_llm, \
             patch('src.subjective_question_generation.utils.llms.gpt4o_mini') as mock_answer_llm, \
             patch('src.subjective_question_generation.langgraph_agents.question_agent.simple_prompt_selector') as mock_prompt_selector:
            
            # Setup mocks
            mock_prompt_selector.obter_prompts_para_crews.return_value = {
                "question_crew_prompt": "Test prompt",
                "answer_crew_prompt": "Test answer prompt"
            }
            
            # Setup LLM mocks
            question_mock_response = Mock()
            question_mock_response.content = f"```json\n{json.dumps(mock_question_response)}\n```"
            mock_question_llm_with_tools = Mock()
            mock_question_llm_with_tools.invoke.return_value = question_mock_response
            mock_question_llm.bind_tools.return_value = mock_question_llm_with_tools
            
            answer_mock_response = Mock()
            answer_mock_response.content = f"```json\n{json.dumps(mock_answer_response)}\n```"
            mock_answer_llm_with_tools = Mock()
            mock_answer_llm_with_tools.invoke.return_value = answer_mock_response
            mock_answer_llm.bind_tools.return_value = mock_answer_llm_with_tools
            
            # Test with dictionary input
            dict_input = {
                "disciplina": "Direito Empresarial",
                "tipo_questao": "padrao",
                "numero_perguntas": 1,
                "environment": "test"
            }
            
            result = run_flow(dict_input)
            
            # Verify conversion and execution
            assert isinstance(result, FlowOutput)
            assert result.status == "sucesso"
            assert result.questao_gerada["disciplina"] == "Direito Empresarial"
    
    def test_workflow_error_handling(self):
        """Test workflow error handling with LLM failures."""
        with patch('src.subjective_question_generation.utils.llms.gemini_flash') as mock_question_llm:
            # Setup mock to raise exception
            mock_question_llm.bind_tools.side_effect = Exception("LLM Connection Error")
            
            flow_input = FlowInput(
                disciplina="Direito Civil",
                tipo_questao=TipoQuestao.PADRAO,
                environment="test"
            )
            
            result = run_flow(flow_input)
            
            # Verify error handling
            assert isinstance(result, FlowOutput)
            assert result.status == "error"
            assert "erro" in result.questao_gerada
            assert "LLM Connection Error" in result.mensagem or "Erro na execução" in result.mensagem

# ===================================================================================================== #
#                                        STATE VALIDATION TESTS                                        #
# ===================================================================================================== #

@pytest.mark.integration
class TestLangGraphStateValidation:
    """Tests for LangGraph state validation and transitions."""
    
    def test_state_transitions_through_workflow(self):
        """Test that state transitions correctly through workflow steps."""
        # Create initial state
        initial_state = LangGraphAgentFactory.create_initial_state(
            disciplina="Direito Civil",
            tipo_questao="padrao",
            environment="test"
        )
        
        # Verify initial state
        assert initial_state["current_step"] == "initialized"
        assert initial_state["step_count"] == 0
        assert initial_state["question_output"] is None
        assert initial_state["answer_output"] is None
        
        # Test state structure
        required_fields = [
            "disciplina", "tipo_questao", "numero_perguntas", "environment",
            "messages", "question_output", "answer_output", "prompts_selecionados",
            "current_step", "quesitos_variaveis", "execution_id", "step_count", "tempo_inicio"
        ]
        
        for field in required_fields:
            assert field in initial_state, f"Missing required field: {field}"
    
    def test_state_data_persistence(self):
        """Test that state data persists correctly through agent executions."""
        # This would test data flow between agents
        # Implementation depends on mocking strategy for individual agents
        pass
    
    def test_state_validation_with_invalid_inputs(self):
        """Test state creation with invalid inputs."""
        # Test invalid tipo_questao
        with pytest.raises(ValueError):
            LangGraphAgentFactory.create_initial_state(
                disciplina="Direito Civil",
                tipo_questao="invalid_type"
            )
        
        # Test invalid tipo_peca
        with pytest.raises(ValueError):
            LangGraphAgentFactory.create_initial_state(
                disciplina="Direito Civil",
                tipo_questao="peca",
                tipo_peca="invalid_peca"
            )

# ===================================================================================================== #
#                                        PERFORMANCE TESTS                                             #
# ===================================================================================================== #

@pytest.mark.slow
@pytest.mark.integration
class TestLangGraphWorkflowPerformance:
    """Performance tests for LangGraph workflow execution."""
    
    def test_workflow_execution_time(self, sample_flow_input):
        """Test that workflow execution completes within reasonable time."""
        with patch('src.subjective_question_generation.utils.llms.gemini_flash') as mock_question_llm, \
             patch('src.subjective_question_generation.utils.llms.gpt4o_mini') as mock_answer_llm, \
             patch('src.subjective_question_generation.langgraph_agents.question_agent.simple_prompt_selector') as mock_prompt_selector:
            
            # Setup fast mock responses
            mock_prompt_selector.obter_prompts_para_crews.return_value = {
                "question_crew_prompt": "Test prompt",
                "answer_crew_prompt": "Test answer prompt"
            }
            
            # Fast mock responses
            mock_response = Mock()
            mock_response.content = '```json\n{"disciplina": "Test", "texto_apoio": "Test", "tipo_texto_apoio": "test", "perguntas": ["Test"], "topicos_avaliacao": []}\n```'
            
            mock_llm_with_tools = Mock()
            mock_llm_with_tools.invoke.return_value = mock_response
            mock_question_llm.bind_tools.return_value = mock_llm_with_tools
            
            answer_mock_response = Mock()
            answer_mock_response.content = '```json\n{"padrao_resposta": "Test response"}\n```'
            mock_answer_llm_with_tools = Mock()
            mock_answer_llm_with_tools.invoke.return_value = answer_mock_response
            mock_answer_llm.bind_tools.return_value = mock_answer_llm_with_tools
            
            # Measure execution time
            start_time = time.time()
            result = run_flow(sample_flow_input)
            execution_time = time.time() - start_time
            
            # Verify performance (should complete within 10 seconds with mocks)
            assert execution_time < 10.0
            assert result.tempo_execucao > 0
    
    def test_memory_usage_during_execution(self, sample_flow_input):
        """Test memory usage during workflow execution."""
        # This would test memory consumption patterns
        # Implementation would require memory profiling tools
        pass

# ===================================================================================================== #
#                                         LOGGING TESTS                                                #
# ===================================================================================================== #

@pytest.mark.integration
class TestLangGraphWorkflowLogging:
    """Tests for logging during workflow execution."""
    
    def test_logging_during_workflow_execution(self, sample_flow_input):
        """Test that workflow execution generates appropriate logs."""
        with patch('src.subjective_question_generation.utils.llms.gemini_flash') as mock_question_llm, \
             patch('src.subjective_question_generation.utils.llms.gpt4o_mini') as mock_answer_llm, \
             patch('src.subjective_question_generation.langgraph_agents.question_agent.simple_prompt_selector') as mock_prompt_selector:
            
            # Setup mocks for quick execution
            mock_prompt_selector.obter_prompts_para_crews.return_value = {
                "question_crew_prompt": "Test prompt",
                "answer_crew_prompt": "Test answer prompt"
            }
            
            mock_response = Mock()
            mock_response.content = '```json\n{"disciplina": "Test", "texto_apoio": "Test", "tipo_texto_apoio": "test", "perguntas": ["Test"], "topicos_avaliacao": []}\n```'
            mock_llm_with_tools = Mock()
            mock_llm_with_tools.invoke.return_value = mock_response
            mock_question_llm.bind_tools.return_value = mock_llm_with_tools
            
            answer_mock_response = Mock()
            answer_mock_response.content = '```json\n{"padrao_resposta": "Test response"}\n```'
            mock_answer_llm_with_tools = Mock()
            mock_answer_llm_with_tools.invoke.return_value = answer_mock_response
            mock_answer_llm.bind_tools.return_value = mock_answer_llm_with_tools
            
            # Execute with logging
            result = run_flow(sample_flow_input)
            
            # Verify execution completed
            assert isinstance(result, FlowOutput)
            assert result.status == "sucesso"
            
            # Log files should be created in debug_logs directory
            import os
            from pathlib import Path
            log_dir = Path("debug_logs")
            if log_dir.exists():
                log_files = list(log_dir.glob("*.json"))
                assert len(log_files) > 0, "No log files were created"
    
    def test_error_logging_during_failures(self):
        """Test that errors are properly logged during workflow failures."""
        with patch('src.subjective_question_generation.utils.llms.gemini_flash') as mock_question_llm:
            # Setup mock to raise exception
            mock_question_llm.bind_tools.side_effect = Exception("Test LLM Error")
            
            flow_input = FlowInput(
                disciplina="Direito Civil",
                tipo_questao=TipoQuestao.PADRAO,
                environment="test"
            )
            
            result = run_flow(flow_input)
            
            # Verify error was handled and logged
            assert result.status == "error"
            assert "Test LLM Error" in result.mensagem or "Erro na execução" in result.mensagem

# ===================================================================================================== #
#                                       DATA VALIDATION TESTS                                          #
# ===================================================================================================== #

@pytest.mark.integration
class TestLangGraphDataValidation:
    """Tests for data validation throughout the workflow."""
    
    def test_input_data_validation(self):
        """Test validation of input data before workflow execution."""
        # Test valid input
        valid_input = {
            "disciplina": "Direito Civil",
            "tipo_questao": "padrao",
            "numero_perguntas": 2
        }
        
        # Should not raise exception
        flow_input = FlowInput(**valid_input)
        assert flow_input.disciplina == "Direito Civil"
        assert flow_input.tipo_questao == TipoQuestao.PADRAO
        
        # Test invalid input
        invalid_input = {
            "disciplina": "",  # Empty disciplina
            "tipo_questao": "invalid_type",
            "numero_perguntas": -1  # Negative number
        }
        
        with pytest.raises(Exception):  # Should raise validation error
            FlowInput(**invalid_input)
    
    def test_output_data_structure_validation(self, sample_flow_input):
        """Test that workflow output has correct structure and data types."""
        with patch('src.subjective_question_generation.utils.llms.gemini_flash') as mock_question_llm, \
             patch('src.subjective_question_generation.utils.llms.gpt4o_mini') as mock_answer_llm, \
             patch('src.subjective_question_generation.langgraph_agents.question_agent.simple_prompt_selector') as mock_prompt_selector:
            
            # Setup mocks
            mock_prompt_selector.obter_prompts_para_crews.return_value = {
                "question_crew_prompt": "Test prompt",
                "answer_crew_prompt": "Test answer prompt"
            }
            
            mock_response = Mock()
            mock_response.content = '```json\n{"disciplina": "Direito Civil", "texto_apoio": "Test content", "tipo_texto_apoio": "situação hipotética", "perguntas": ["Pergunta 1", "Pergunta 2"], "topicos_avaliacao": []}\n```'
            mock_llm_with_tools = Mock()
            mock_llm_with_tools.invoke.return_value = mock_response
            mock_question_llm.bind_tools.return_value = mock_llm_with_tools
            
            answer_mock_response = Mock()
            answer_mock_response.content = '```json\n{"padrao_resposta": "Resposta detalhada"}\n```'
            mock_answer_llm_with_tools = Mock()
            mock_answer_llm_with_tools.invoke.return_value = answer_mock_response
            mock_answer_llm.bind_tools.return_value = mock_answer_llm_with_tools
            
            result = run_flow(sample_flow_input)
            
            # Validate FlowOutput structure
            assert isinstance(result, FlowOutput)
            assert hasattr(result, 'questao_gerada')
            assert hasattr(result, 'tempo_execucao')
            assert hasattr(result, 'status')
            assert hasattr(result, 'mensagem')
            assert hasattr(result, 'arquivo_salvo')
            
            # Validate data types
            assert isinstance(result.questao_gerada, dict)
            assert isinstance(result.tempo_execucao, (int, float))
            assert isinstance(result.status, str)
            assert isinstance(result.mensagem, str)
            assert isinstance(result.arquivo_salvo, str)
            
            # Validate questao_gerada content
            questao = result.questao_gerada
            required_fields = ['disciplina', 'texto_apoio', 'perguntas', 'padrao_resposta']
            for field in required_fields:
                assert field in questao, f"Missing required field in questao_gerada: {field}"