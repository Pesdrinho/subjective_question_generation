"""
Comprehensive unit tests for LangGraph agents.

Tests each agent in isolation, verifying outputs, error handling,
and integration with the LangGraph workflow system.
"""

import pytest
import json
import asyncio
from unittest.mock import Mock, MagicMock, patch, AsyncMock
from typing import Dict, Any, List
from datetime import datetime
import time

# Test imports
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.subjective_question_generation.langgraph_agents.question_agent import QuestionAgent
from src.subjective_question_generation.langgraph_agents.answer_agent import AnswerAgent
from src.subjective_question_generation.langgraph_agents.agent_factory import LangGraphAgentFactory
from src.subjective_question_generation.langgraph_agents.state_models import LangGraphState
from src.subjective_question_generation.models.base import TipoQuestao, TipoPeca, TopicoAvaliacao
from src.subjective_question_generation.models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

# ===================================================================================================== #
#                                           FIXTURES                                                   #
# ===================================================================================================== #

@pytest.fixture
def mock_llm_response():
    """Mock response from LLM with valid JSON structure."""
    response_content = """```json
{
  "disciplina": "Direito Civil",
  "texto_apoio": "João, proprietário de um imóvel urbano, celebrou contrato de locação residencial com Maria pelo prazo de 30 meses, com início em janeiro de 2023. O contrato previa aluguel mensal de R$ 2.000,00, reajuste anual pelo IGPM, e depósito caução equivalente a três meses de aluguel. Após 18 meses de cumprimento regular do contrato, Maria perdeu o emprego e passou a atrasar sistematicamente o pagamento do aluguel. João, após três meses de inadimplência consecutiva, notificou Maria para desocupação voluntária no prazo de 30 dias. Maria, alegando dificuldades financiais temporárias e boa-fé, solicitou dilação do prazo e propôs acordo para quitação parcelada dos valores em atraso.",
  "tipo_texto_apoio": "situação hipotética",
  "perguntas": [
    "Analise a situação jurídica apresentada sob a ótica da Lei nº 8.245/91 (Lei do Inquilinato), identificando os direitos e deveres de ambas as partes contratuais.",
    "Considerando os princípios da função social do contrato e da boa-fé objetiva, avalie a conduta de Maria e as alternativas jurídicas disponíveis para João na resolução do conflito."
  ],
  "topicos_avaliacao": [
    {
      "topico_principal": "Locação Residencial Urbana",
      "subtopicos": ["Lei do Inquilinato", "Inadimplência", "Rescisão contratual"],
      "relevancia": "alta"
    },
    {
      "topico_principal": "Princípios Contratuais",
      "subtopicos": ["Função social do contrato", "Boa-fé objetiva", "Teoria do adimplemento substancial"],
      "relevancia": "alta"
    }
  ]
}
```"""
    
    mock_response = Mock()
    mock_response.content = response_content
    return mock_response

@pytest.fixture
def mock_answer_llm_response():
    """Mock response from LLM for answer generation."""
    response_content = """```json
{
  "padrao_resposta": "RESPOSTA ESPERADA:\n\n1. ANÁLISE JURÍDICA DA LOCAÇÃO:\n\nA situação apresenta contrato de locação residencial urbana regido pela Lei nº 8.245/91. Os elementos essenciais estão presentes: locador (João), locatário (Maria), imóvel urbano destinado à residência, prazo determinado (30 meses) e aluguel (R$ 2.000,00).\n\nDireitos e deveres das partes:\n- Locador: receber aluguel pontualmente, reaver o imóvel ao final do contrato, exigir cumprimento das obrigações contratuais\n- Locatário: pagar aluguel e encargos, usar o imóvel conforme destinação, conservar o bem\n\n2. INADIMPLÊNCIA E PRINCÍPIOS CONTRATUAIS:\n\nA inadimplência de Maria por três meses consecutivos configura descumprimento grave do contrato, autorizando João a pleitear a rescisão (art. 9º, III, Lei 8.245/91). Contudo, a aplicação da boa-fé objetiva e função social do contrato exige análise das circunstâncias:\n\n- Boa-fé de Maria: demonstrada pelo cumprimento regular por 18 meses e proposta de acordo\n- Função social: deve ser ponderada com o direito de propriedade de João\n- Teoria do adimplemento substancial: pode ser aplicada considerando o histórico de pagamentos\n\nAlternativas jurídicas para João:\n1. Ação de despejo por falta de pagamento (art. 62, I)\n2. Ação de cobrança cumulada com despejo\n3. Negociação extrajudicial considerando a proposta de Maria\n4. Aplicação de cláusula penal se prevista no contrato"
}
```"""
    
    mock_response = Mock()
    mock_response.content = response_content
    return mock_response

@pytest.fixture
def sample_langgraph_state():
    """Sample LangGraph state for testing."""
    return LangGraphState(
        disciplina="Direito Civil",
        tipo_questao=TipoQuestao.PADRAO,
        tipo_peca=None,
        numero_perguntas=2,
        environment="test",
        messages=[],
        question_output=None,
        answer_output=None,
        prompts_selecionados={
            "question_crew_prompt": "Você é um especialista em Direito Civil...",
            "answer_crew_prompt": "Você é um especialista em elaboração de padrões de resposta..."
        },
        current_step="initialized",
        quesitos_variaveis=[],
        execution_id="test_exec_123",
        step_count=0,
        tempo_inicio=time.time()
    )

@pytest.fixture
def sample_question_output():
    """Sample QuestionCrewOutput for testing."""
    return QuestionCrewOutput(
        disciplina="Direito Civil",
        texto_apoio="Texto de apoio de exemplo para testes",
        tipo_texto_apoio="situação hipotética",
        perguntas=["Pergunta 1 de teste", "Pergunta 2 de teste"],
        topicos_avaliacao=[
            TopicoAvaliacao(
                topico_principal="Direito das Obrigações",
                subtopicos=["Contratos", "Responsabilidade Civil"],
                relevancia="alta"
            )
        ]
    )

# ===================================================================================================== #
#                                        QUESTION AGENT TESTS                                          #
# ===================================================================================================== #

class TestQuestionAgent:
    """Test suite for QuestionAgent functionality."""
    
    def test_question_agent_initialization(self):
        """Test QuestionAgent initializes correctly."""
        agent = QuestionAgent()
        
        assert agent.llm is not None
        assert agent.tools is not None
        assert len(agent.tools) > 0
        assert agent.parser is not None
    
    def test_question_agent_creates_node(self):
        """Test that QuestionAgent creates a valid node function."""
        agent = QuestionAgent()
        node_func = agent.create_agent_node()
        
        assert callable(node_func)
    
    @patch('src.subjective_question_generation.langgraph_agents.question_agent.simple_prompt_selector')
    @patch('src.subjective_question_generation.utils.llms.gemini_flash')
    def test_question_agent_node_execution_success(self, mock_llm, mock_prompt_selector, 
                                                   sample_langgraph_state, mock_llm_response):
        """Test successful execution of QuestionAgent node."""
        # Setup mocks
        mock_prompt_selector.obter_prompts_para_crews.return_value = {
            "question_crew_prompt": "Test prompt for question generation"
        }
        
        # Mock LLM chain
        mock_llm_with_tools = Mock()
        mock_llm_with_tools.invoke.return_value = mock_llm_response
        mock_llm.bind_tools.return_value = mock_llm_with_tools
        
        # Execute agent node
        agent = QuestionAgent()
        node_func = agent.create_agent_node()
        result = node_func(sample_langgraph_state)
        
        # Assertions
        assert "question_output" in result
        assert isinstance(result["question_output"], QuestionCrewOutput)
        assert result["question_output"].disciplina == "Direito Civil"
        assert len(result["question_output"].perguntas) == 2
        assert result["current_step"] == "question_completed"
        assert result["step_count"] == 1
        
        # Verify messages were added
        assert "messages" in result
        assert len(result["messages"]) > 0
    
    @patch('src.subjective_question_generation.utils.llms.gemini_flash')
    def test_question_agent_node_execution_error(self, mock_llm, sample_langgraph_state):
        """Test QuestionAgent node handles errors gracefully."""
        # Setup mock to raise exception
        mock_llm_with_tools = Mock()
        mock_llm_with_tools.invoke.side_effect = Exception("LLM API Error")
        mock_llm.bind_tools.return_value = mock_llm_with_tools
        
        # Execute agent node
        agent = QuestionAgent()
        node_func = agent.create_agent_node()
        result = node_func(sample_langgraph_state)
        
        # Assertions for error handling
        assert "question_output" in result
        assert isinstance(result["question_output"], QuestionCrewOutput)
        assert "Erro na execução" in result["question_output"].texto_apoio
        assert result["current_step"] == "question_error"
    
    def test_question_agent_json_cleaning(self):
        """Test JSON cleaning functionality."""
        agent = QuestionAgent()
        
        # Test with markdown formatting
        raw_json = """```json
        {"test": "value"}
        ```"""
        cleaned = agent._limpar_json(raw_json)
        assert cleaned == '{"test": "value"}'
        
        # Test with BOM
        raw_json_with_bom = '\ufeff{"test": "value"}'
        cleaned = agent._limpar_json(raw_json_with_bom)
        assert cleaned == '{"test": "value"}'
        
        # Test with invisible characters
        raw_json_with_invisible = '{"test": "value\u200b"}'
        cleaned = agent._limpar_json(raw_json_with_invisible)
        assert cleaned == '{"test": "value"}'
    
    @patch('src.subjective_question_generation.utils.llms.gemini_flash')
    def test_question_agent_invalid_json_fallback(self, mock_llm, sample_langgraph_state):
        """Test QuestionAgent handles invalid JSON with fallback."""
        # Mock response with invalid JSON
        mock_response = Mock()
        mock_response.content = "Invalid JSON response from LLM"
        
        mock_llm_with_tools = Mock()
        mock_llm_with_tools.invoke.return_value = mock_response
        mock_llm.bind_tools.return_value = mock_llm_with_tools
        
        # Execute agent node
        agent = QuestionAgent()
        node_func = agent.create_agent_node()
        result = node_func(sample_langgraph_state)
        
        # Should still return valid QuestionCrewOutput as fallback
        assert "question_output" in result
        assert isinstance(result["question_output"], QuestionCrewOutput)
        assert result["question_output"].disciplina == sample_langgraph_state["disciplina"]

# ===================================================================================================== #
#                                         ANSWER AGENT TESTS                                           #
# ===================================================================================================== #

class TestAnswerAgent:
    """Test suite for AnswerAgent functionality."""
    
    def test_answer_agent_initialization(self):
        """Test AnswerAgent initializes correctly."""
        agent = AnswerAgent()
        
        assert agent.llm is not None
        assert agent.tools is not None
        assert len(agent.tools) > 0
        assert agent.parser is not None
    
    def test_answer_agent_creates_node(self):
        """Test that AnswerAgent creates a valid node function."""
        agent = AnswerAgent()
        node_func = agent.create_agent_node()
        
        assert callable(node_func)
    
    @patch('src.subjective_question_generation.utils.llms.gpt4o_mini')
    def test_answer_agent_node_execution_success(self, mock_llm, sample_langgraph_state, 
                                                 sample_question_output, mock_answer_llm_response):
        """Test successful execution of AnswerAgent node."""
        # Setup state with question_output
        sample_langgraph_state["question_output"] = sample_question_output
        
        # Mock LLM chain
        mock_llm_with_tools = Mock()
        mock_llm_with_tools.invoke.return_value = mock_answer_llm_response
        mock_llm.bind_tools.return_value = mock_llm_with_tools
        
        # Execute agent node
        agent = AnswerAgent()
        node_func = agent.create_agent_node()
        result = node_func(sample_langgraph_state)
        
        # Assertions
        assert "answer_output" in result
        assert isinstance(result["answer_output"], AnswerCrewOutput)
        assert "RESPOSTA ESPERADA" in result["answer_output"].padrao_resposta
        assert result["current_step"] == "answer_completed"
        assert result["step_count"] == 1
        
        # Verify messages were added
        assert "messages" in result
        assert len(result["messages"]) > 0
    
    def test_answer_agent_missing_question_output(self, sample_langgraph_state):
        """Test AnswerAgent handles missing question_output gracefully."""
        # Ensure question_output is None
        sample_langgraph_state["question_output"] = None
        
        # Execute agent node
        agent = AnswerAgent()
        node_func = agent.create_agent_node()
        result = node_func(sample_langgraph_state)
        
        # Should handle error gracefully
        assert "answer_output" in result
        assert isinstance(result["answer_output"], AnswerCrewOutput)
        assert "Erro na execução" in result["answer_output"].padrao_resposta
        assert result["current_step"] == "answer_error"
    
    @patch('src.subjective_question_generation.utils.llms.gpt4o_mini')
    def test_answer_agent_node_execution_error(self, mock_llm, sample_langgraph_state, sample_question_output):
        """Test AnswerAgent node handles errors gracefully."""
        sample_langgraph_state["question_output"] = sample_question_output
        
        # Setup mock to raise exception
        mock_llm_with_tools = Mock()
        mock_llm_with_tools.invoke.side_effect = Exception("LLM API Error")
        mock_llm.bind_tools.return_value = mock_llm_with_tools
        
        # Execute agent node
        agent = AnswerAgent()
        node_func = agent.create_agent_node()
        result = node_func(sample_langgraph_state)
        
        # Assertions for error handling
        assert "answer_output" in result
        assert isinstance(result["answer_output"], AnswerCrewOutput)
        assert "Erro na execução" in result["answer_output"].padrao_resposta
        assert result["current_step"] == "answer_error"
    
    def test_answer_agent_json_cleaning(self):
        """Test JSON cleaning functionality."""
        agent = AnswerAgent()
        
        # Test cleaning functionality (same as QuestionAgent)
        raw_json = """```json
        {"padrao_resposta": "Test response"}
        ```"""
        cleaned = agent._limpar_json(raw_json)
        assert cleaned == '{"padrao_resposta": "Test response"}'

# ===================================================================================================== #
#                                       AGENT FACTORY TESTS                                            #
# ===================================================================================================== #

class TestLangGraphAgentFactory:
    """Test suite for LangGraphAgentFactory functionality."""
    
    def test_create_question_generation_workflow(self):
        """Test workflow creation and structure."""
        workflow = LangGraphAgentFactory.create_question_generation_workflow()
        
        # Test workflow is created successfully
        assert workflow is not None
        
        # Test that workflow can be invoked (basic structure test)
        # Note: Full execution would require actual LLM calls
    
    def test_create_initial_state(self):
        """Test initial state creation with various parameters."""
        # Test with minimal parameters
        state = LangGraphAgentFactory.create_initial_state(
            disciplina="Direito Civil",
            tipo_questao="padrao"
        )
        
        assert state["disciplina"] == "Direito Civil"
        assert state["tipo_questao"] == TipoQuestao.PADRAO
        assert state["tipo_peca"] is None
        assert state["numero_perguntas"] == 2
        assert state["environment"] == "prod"
        assert state["current_step"] == "initialized"
        assert state["step_count"] == 0
        assert len(state["messages"]) == 0
        assert state["question_output"] is None
        assert state["answer_output"] is None
    
    def test_create_initial_state_with_all_parameters(self):
        """Test initial state creation with all parameters."""
        prompts = {
            "question_crew_prompt": "Test question prompt",
            "answer_crew_prompt": "Test answer prompt"
        }
        
        state = LangGraphAgentFactory.create_initial_state(
            disciplina="Direito Penal",
            tipo_questao="peca",
            tipo_peca="peticao_inicial",
            numero_perguntas=3,
            environment="test",
            prompts_selecionados=prompts,
            execution_id="test_123"
        )
        
        assert state["disciplina"] == "Direito Penal"
        assert state["tipo_questao"] == TipoQuestao.PECA
        assert state["tipo_peca"] == TipoPeca.PETICAO_INICIAL
        assert state["numero_perguntas"] == 3
        assert state["environment"] == "test"
        assert state["prompts_selecionados"] == prompts
        assert state["execution_id"] == "test_123"

# ===================================================================================================== #
#                                       INTEGRATION TESTS                                              #
# ===================================================================================================== #

@pytest.mark.integration
class TestLangGraphAgentsIntegration:
    """Integration tests for LangGraph agents working together."""
    
    @patch('src.subjective_question_generation.utils.llms.gemini_flash')
    @patch('src.subjective_question_generation.utils.llms.gpt4o_mini')
    @patch('src.subjective_question_generation.langgraph_agents.question_agent.simple_prompt_selector')
    def test_full_workflow_execution(self, mock_prompt_selector, mock_answer_llm, mock_question_llm,
                                   mock_llm_response, mock_answer_llm_response):
        """Test complete workflow execution from question to answer generation."""
        # Setup mocks
        mock_prompt_selector.obter_prompts_para_crews.return_value = {
            "question_crew_prompt": "Test question prompt"
        }
        
        # Mock question LLM
        mock_question_llm_with_tools = Mock()
        mock_question_llm_with_tools.invoke.return_value = mock_llm_response
        mock_question_llm.bind_tools.return_value = mock_question_llm_with_tools
        
        # Mock answer LLM
        mock_answer_llm_with_tools = Mock()
        mock_answer_llm_with_tools.invoke.return_value = mock_answer_llm_response
        mock_answer_llm.bind_tools.return_value = mock_answer_llm_with_tools
        
        # Create workflow and initial state
        workflow = LangGraphAgentFactory.create_question_generation_workflow()
        initial_state = LangGraphAgentFactory.create_initial_state(
            disciplina="Direito Civil",
            tipo_questao="padrao",
            prompts_selecionados={
                "question_crew_prompt": "Test question prompt",
                "answer_crew_prompt": "Test answer prompt"
            }
        )
        
        # Execute workflow
        final_state = workflow.invoke(initial_state)
        
        # Assertions
        assert final_state["question_output"] is not None
        assert isinstance(final_state["question_output"], QuestionCrewOutput)
        assert final_state["answer_output"] is not None
        assert isinstance(final_state["answer_output"], AnswerCrewOutput)
        assert final_state["current_step"] == "answer_completed"
        assert final_state["step_count"] == 2
    
    def test_state_persistence_through_workflow(self):
        """Test that state data persists correctly through the workflow."""
        # This test would verify that data flows correctly between agents
        # Implementation would depend on mocking strategy
        pass

# ===================================================================================================== #
#                                      PERFORMANCE TESTS                                               #
# ===================================================================================================== #

@pytest.mark.slow
class TestLangGraphAgentsPerformance:
    """Performance tests for LangGraph agents."""
    
    def test_agent_initialization_time(self):
        """Test that agents initialize within reasonable time."""
        start_time = time.time()
        
        question_agent = QuestionAgent()
        answer_agent = AnswerAgent()
        
        initialization_time = time.time() - start_time
        
        # Should initialize quickly (under 1 second)
        assert initialization_time < 1.0
    
    def test_workflow_creation_time(self):
        """Test workflow creation performance."""
        start_time = time.time()
        
        workflow = LangGraphAgentFactory.create_question_generation_workflow()
        
        creation_time = time.time() - start_time
        
        # Should create quickly (under 2 seconds)
        assert creation_time < 2.0

# ===================================================================================================== #
#                                        ERROR SCENARIOS                                               #
# ===================================================================================================== #

class TestLangGraphAgentsErrorHandling:
    """Test error handling scenarios for LangGraph agents."""
    
    def test_question_agent_with_invalid_state(self):
        """Test QuestionAgent handles invalid state gracefully."""
        agent = QuestionAgent()
        node_func = agent.create_agent_node()
        
        # Create invalid state (missing required fields)
        invalid_state = {}
        
        # Should handle gracefully without crashing
        try:
            result = node_func(invalid_state)
            # Should return some form of error response
            assert "question_output" in result or "error" in str(result)
        except Exception as e:
            # Acceptable if it raises a specific handled exception
            assert "disciplina" in str(e) or "tipo_questao" in str(e)
    
    def test_answer_agent_with_malformed_question_output(self, sample_langgraph_state):
        """Test AnswerAgent handles malformed question output."""
        # Set malformed question_output
        sample_langgraph_state["question_output"] = "invalid_output"
        
        agent = AnswerAgent()
        node_func = agent.create_agent_node()
        result = node_func(sample_langgraph_state)
        
        # Should handle gracefully
        assert "answer_output" in result
        assert isinstance(result["answer_output"], AnswerCrewOutput)