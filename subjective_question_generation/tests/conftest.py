"""
Configurações e fixtures compartilhadas para testes.

Este módulo fornece fixtures pytest para testes de integração,
unidade e validação do sistema de geração de questões jurídicas.
"""

import pytest
import os
import json
import tempfile
import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional
from unittest.mock import Mock, MagicMock, AsyncMock

# Configurar o path para importações
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from subjective_question_generation.models.base import (
    TipoQuestao, TipoPeca, QuesitoCriterio, QuesitosFixos, 
    PerguntaComResposta, ReferenciaLegal
)
from subjective_question_generation.models.flow_models import (
    FlowInput, FlowState, FlowOutput, FlowMetadata, ExecutionStep, ExecutionStatus, CrewType
)
from subjective_question_generation.models.crew_outputs import (
    QuestionCrewOutput, AnswerCrewOutput, FormatterCrewOutput
)
from subjective_question_generation.models.final_output import QuestaoJuridica
from subjective_question_generation.utils.crew_helpers import CrewConditionChecker, CrewConfigLoader
from subjective_question_generation.utils.state_validators import FlowStateValidator
from subjective_question_generation.flow.flow_manager import FlowManager

# ===================================================================================================== #
#                                        FIXTURES DE CONFIGURAÇÃO                                      #
# ===================================================================================================== #

@pytest.fixture(scope="session")
def temp_output_dir():
    """Cria diretório temporário para outputs de teste."""
    with tempfile.TemporaryDirectory(prefix="test_questoes_") as temp_dir:
        yield temp_dir

@pytest.fixture(scope="session")
def test_config():
    """Configurações gerais para testes."""
    return {
        "timeout": 30,
        "max_retries": 3,
        "test_environment": "test",
        "log_level": "DEBUG"
    }

@pytest.fixture
def mock_openai_key(monkeypatch):
    """Mock da chave da OpenAI para testes."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-mock")

# ===================================================================================================== #
#                                        FIXTURES DE DADOS BASE                                        #
# ===================================================================================================== #

@pytest.fixture
def disciplinas_validas():
    """Lista de disciplinas válidas para testes."""
    return [
        "Direito Constitucional",
        "Direito Administrativo",
        "Direito Civil",
        "Direito Penal",
        "Direito Processual Civil",
        "Direito do Trabalho"
    ]

@pytest.fixture
def quesito_criterio_sample():
    """Exemplo de quesito critério para testes."""
    return QuesitoCriterio(
        conceito_0="Resposta inexistente ou totalmente inadequada",
        conceito_1="Resposta básica com graves deficiências",
        conceito_2="Resposta adequada com algumas falhas",
        conceito_3="Resposta boa com pontos bem desenvolvidos",
        conceito_4="Resposta exemplar e completa"
    )

@pytest.fixture
def quesitos_fixos_sample(quesito_criterio_sample):
    """Exemplo de quesitos fixos para testes."""
    return QuesitosFixos(
        argumentacao=quesito_criterio_sample,
        raciocinio=quesito_criterio_sample,
        comunicacao=quesito_criterio_sample,
        vernaculo=quesito_criterio_sample,
        linguagem_juridica=quesito_criterio_sample
    )

@pytest.fixture
def pergunta_com_resposta_sample():
    """Exemplo de pergunta com resposta para testes."""
    return PerguntaComResposta(
        pergunta="Analise os princípios constitucionais aplicáveis ao caso.",
        padrao_resposta="O caso envolve os princípios da legalidade, isonomia e devido processo legal...",
        sugestao_resposta="Com base na análise constitucional, verifica-se que..."
    )

@pytest.fixture
def referencia_legal_sample():
    """Exemplo de referência legal para testes."""
    return ReferenciaLegal(
        tipo="Constituição Federal",
        numero="1988",
        artigo="5º",
        descricao="Direitos e garantias fundamentais",
        url="http://www.planalto.gov.br/ccivil_03/constituicao/constituicao.htm"
    )

# ===================================================================================================== #
#                                        FIXTURES DE FLOW INPUT                                        #
# ===================================================================================================== #

@pytest.fixture
def flow_input_padrao():
    """FlowInput para questão padrão."""
    return FlowInput(
        disciplina="Direito Constitucional",
        tipo_questao=TipoQuestao.PADRAO,
        numero_perguntas=2,
        nivel_complexidade="intermediário"
    )

@pytest.fixture
def flow_input_parecer():
    """FlowInput para questão parecer."""
    return FlowInput(
        disciplina="Direito Administrativo",
        tipo_questao=TipoQuestao.PARECER,
        numero_perguntas=3,
        nivel_complexidade="avançado"
    )

@pytest.fixture
def flow_input_peca():
    """FlowInput para questão peça."""
    return FlowInput(
        disciplina="Direito Processual Civil",
        tipo_questao=TipoQuestao.PECA,
        tipo_peca=TipoPeca.CONTESTACAO,
        numero_perguntas=1,
        nivel_complexidade="intermediário"
    )

@pytest.fixture
def flow_inputs_all_types(flow_input_padrao, flow_input_parecer, flow_input_peca):
    """Todos os tipos de FlowInput para testes abrangentes."""
    return {
        "padrao": flow_input_padrao,
        "parecer": flow_input_parecer,
        "peca": flow_input_peca
    }

# ===================================================================================================== #
#                                        FIXTURES DE FLOW STATE                                        #
# ===================================================================================================== #

@pytest.fixture
def flow_metadata_sample():
    """Metadata de flow para testes."""
    return FlowMetadata(
        flow_id="test-flow-12345",
        execution_start=datetime.now(),
        total_tokens_used=1500,
        success_rate=1.0,
        environment="test"
    )

@pytest.fixture
def execution_step_sample():
    """Exemplo de execution step para testes."""
    return ExecutionStep(
        step_id="step-12345",
        crew_type=CrewType.QUESTION,
        status=ExecutionStatus.COMPLETED,
        start_time=datetime.now(),
        end_time=datetime.now(),
        duration_seconds=45.2,
        tokens_used=500
    )

@pytest.fixture
def flow_state_initial(flow_input_padrao, flow_metadata_sample):
    """Estado inicial de flow para testes."""
    return FlowState(
        state_id="test-state-12345",
        metadata=flow_metadata_sample,
        disciplina=flow_input_padrao.disciplina,
        tipo_questao=flow_input_padrao.tipo_questao,
        is_completed=False,
        has_errors=False
    )

@pytest.fixture
def flow_state_completed(flow_state_initial, execution_step_sample):
    """Estado completo de flow para testes."""
    # Criar uma cópia para evitar mutação do fixture original
    completed_metadata = FlowMetadata(
        flow_id=flow_state_initial.metadata.flow_id,
        execution_start=flow_state_initial.metadata.execution_start,
        execution_end=flow_state_initial.metadata.execution_start + timedelta(seconds=45),
        total_duration=45.0,
        total_tokens_used=flow_state_initial.metadata.total_tokens_used,
        success_rate=flow_state_initial.metadata.success_rate,
        environment=flow_state_initial.metadata.environment
    )
    
    return FlowState(
        state_id=flow_state_initial.state_id,
        metadata=completed_metadata,
        disciplina=flow_state_initial.disciplina,
        tipo_questao=flow_state_initial.tipo_questao,
        is_completed=True,
        has_errors=False,
        execution_steps=[execution_step_sample]
    )

# ===================================================================================================== #
#                                        FIXTURES DE CREW OUTPUTS                                      #
# ===================================================================================================== #

@pytest.fixture
def question_crew_output_sample(pergunta_com_resposta_sample):
    """Exemplo de output da Question Crew."""
    return QuestionCrewOutput(
        texto_apoio="Texto de apoio sobre direito constitucional para a questão de teste...",
        perguntas=[pergunta_com_resposta_sample],
        topicos_avaliacao=["Princípios constitucionais", "Direitos fundamentais"],
        referencias_legais=[],
        metadata_geracao={
            "timestamp": datetime.now().isoformat(),
            "crew": "question_crew",
            "tipo_questao": "padrao"
        }
    )

@pytest.fixture
def answer_crew_output_sample(pergunta_com_resposta_sample, referencia_legal_sample):
    """Exemplo de output da Answer Crew."""
    return AnswerCrewOutput(
        perguntas_com_respostas=[pergunta_com_resposta_sample],
        padrao_resposta_geral="Análise geral sobre os aspectos constitucionais relevantes...",
        referencias_legais=[referencia_legal_sample],
        metadata_resposta={
            "timestamp": datetime.now().isoformat(),
            "crew": "answer_crew",
            "total_referencias": 1
        }
    )

@pytest.fixture
def formatter_crew_output_sample(quesitos_fixos_sample):
    """Exemplo de output da Formatter Crew."""
    return FormatterCrewOutput(
        quesitos_fixos=quesitos_fixos_sample,
        quesitos_especificos=[],
        criterios_avaliacao=["Conhecimento técnico", "Capacidade de análise"],
        metadata_formatacao={
            "timestamp": datetime.now().isoformat(),
            "crew": "formatter_crew",
            "total_quesitos": 5
        }
    )

# ===================================================================================================== #
#                                        FIXTURES DE QUESTÃO FINAL                                     #
# ===================================================================================================== #

@pytest.fixture
def questao_juridica_padrao(pergunta_com_resposta_sample, quesitos_fixos_sample, referencia_legal_sample):
    """Questão jurídica completa tipo PADRÃO."""
    return QuestaoJuridica(
        id_questao="quest-test-12345",
        id_materia="MAT-001",
        disciplina="Direito Constitucional",
        texto_apoio="Texto de apoio completo sobre direito constitucional com mais de 50 caracteres para atender aos requisitos mínimos de validação...",
        tipo_texto_apoio="situação hipotética",
        perguntas=["Qual a aplicabilidade dos direitos fundamentais?"],
        perguntas_com_respostas=[pergunta_com_resposta_sample],
        padrao_resposta_geral="Resposta geral integrada que explica todos os aspectos da questão...",
        quesitos_fixos=quesitos_fixos_sample,
        quesitos_especificos=[],
        referencias_legais=[referencia_legal_sample],
        data_geracao=datetime.now(),
        versao_sistema="2.0.0"
    )

@pytest.fixture
def questao_juridica_parecer(quesitos_fixos_sample, referencia_legal_sample):
    """Questão jurídica completa tipo PARECER."""
    perguntas_parecer = [
        PerguntaComResposta(
            pergunta="Relatório sobre a situação apresentada.",
            padrao_resposta="Análise detalhada dos fatos...",
            sugestao_resposta="RELATÓRIO: Os fatos apresentados demonstram..."
        ),
        PerguntaComResposta(
            pergunta="Fundamentação jurídica aplicável.",
            padrao_resposta="Base legal e doutrinária...",
            sugestao_resposta="FUNDAMENTAÇÃO: Com base no ordenamento jurídico..."
        ),
        PerguntaComResposta(
            pergunta="Conclusão e parecer final.",
            padrao_resposta="Síntese conclusiva...",
            sugestao_resposta="CONCLUSÃO: Diante do exposto, conclui-se que..."
        )
    ]
    
    return QuestaoJuridica(
        id_questao="quest-parecer-12345",
        id_materia="MAT-002",
        disciplina="Direito Administrativo",
        texto_apoio="Narrativa completa da situação para parecer jurídico com extensão adequada para análise complexa de direito administrativo...",
        tipo_texto_apoio="evento contextualizador",
        perguntas=[
            "Relatório sobre a situação apresentada.",
            "Fundamentação jurídica aplicável.",
            "Conclusão e parecer final."
        ],
        perguntas_com_respostas=perguntas_parecer,
        padrao_resposta_geral="Padrão de resposta integrado para parecer jurídico completo...",
        quesitos_fixos=quesitos_fixos_sample,
        quesitos_especificos=[],
        referencias_legais=[referencia_legal_sample],
        data_geracao=datetime.now(),
        versao_sistema="2.0.0"
    )

@pytest.fixture
def questao_juridica_peca(quesitos_fixos_sample, referencia_legal_sample):
    """Questão jurídica completa tipo PEÇA."""
    comando_peca = PerguntaComResposta(
        pergunta="Elabore contestação fundamentada contra a ação proposta.",
        padrao_resposta="Estratégia de defesa processual...",
        sugestao_resposta="CONTESTAÇÃO: Vem o réu, por seu procurador..."
    )
    
    return QuestaoJuridica(
        id_questao="quest-peca-12345",
        id_materia="MAT-003",
        disciplina="Direito Processual Civil",
        texto_apoio="Situação fática processual para elaboração de peça jurídica com contexto suficiente para contestação fundamentada...",
        tipo_texto_apoio="situação hipotética",
        perguntas=["Elabore contestação fundamentada contra a ação proposta."],
        perguntas_com_respostas=[comando_peca],
        padrao_resposta_geral="Padrão de resposta para elaboração de peça processual...",
        quesitos_fixos=quesitos_fixos_sample,
        quesitos_especificos=[],
        referencias_legais=[referencia_legal_sample],
        data_geracao=datetime.now(),
        versao_sistema="2.0.0"
    )

# ===================================================================================================== #
#                                        FIXTURES DE COMPONENTES                                       #
# ===================================================================================================== #

@pytest.fixture
def crew_condition_checker():
    """CrewConditionChecker para testes."""
    return CrewConditionChecker({
        "tipo_questao": "padrao",
        "disciplina": "Direito Constitucional"
    })

@pytest.fixture
def flow_manager_mock(temp_output_dir):
    """FlowManager com configurações de teste."""
    return FlowManager(
        output_dir=temp_output_dir,
        log_level="DEBUG",
        save_intermediate=True
    )

# ===================================================================================================== #
#                                        FIXTURES DE MOCKS                                            #
# ===================================================================================================== #

@pytest.fixture
def mock_crewai_agent():
    """Mock de agente CrewAI."""
    mock_agent = Mock()
    mock_agent.role = "Test Agent"
    mock_agent.goal = "Test Goal"
    mock_agent.backstory = "Test Backstory"
    return mock_agent

@pytest.fixture
def mock_crewai_task():
    """Mock de task CrewAI."""
    mock_task = Mock()
    mock_task.description = "Test Task"
    mock_task.expected_output = "Test Output"
    return mock_task

@pytest.fixture
def mock_crewai_crew():
    """Mock de crew CrewAI."""
    mock_crew = Mock()
    mock_crew.kickoff = AsyncMock(return_value="Mock Result")
    mock_crew.kickoff_async = AsyncMock(return_value="Mock Async Result")
    return mock_crew

@pytest.fixture
def mock_llm_response():
    """Mock de resposta de LLM."""
    return {
        "choices": [{
            "message": {
                "content": "Resposta mock do LLM para testes"
            }
        }],
        "usage": {
            "total_tokens": 150
        }
    }

# ===================================================================================================== #
#                                        FIXTURES DE VALIDAÇÃO                                        #
# ===================================================================================================== #

@pytest.fixture
def flow_state_validator():
    """Instância do validador de estado para testes."""
    return FlowStateValidator()

@pytest.fixture
def invalid_flow_inputs():
    """Exemplos de FlowInputs inválidos para testes de validação."""
    return [
        # Disciplina vazia
        FlowInput(disciplina="", tipo_questao=TipoQuestao.PADRAO),
        # Disciplina inválida
        FlowInput(disciplina="Direito Inexistente", tipo_questao=TipoQuestao.PADRAO),
        # PEÇA sem tipo_peca
        FlowInput(disciplina="Direito Civil", tipo_questao=TipoQuestao.PECA),
        # PADRÃO com tipo_peca
        FlowInput(
            disciplina="Direito Civil", 
            tipo_questao=TipoQuestao.PADRAO,
            tipo_peca=TipoPeca.CONTESTACAO
        ),
        # Número de perguntas inválido
        FlowInput(
            disciplina="Direito Civil",
            tipo_questao=TipoQuestao.PADRAO,
            numero_perguntas=0
        )
    ]

# ===================================================================================================== #
#                                        FIXTURES DE INTEGRAÇÃO                                       #
# ===================================================================================================== #

@pytest.fixture
def integration_test_data():
    """Dados para testes de integração."""
    return {
        "disciplinas_teste": [
            "Direito Constitucional",
            "Direito Administrativo"
        ],
        "tipos_questao_teste": [
            TipoQuestao.PADRAO,
            TipoQuestao.PARECER,
            TipoQuestao.PECA
        ],
        "timeouts": {
            "quick": 30,
            "normal": 60,
            "slow": 120
        }
    }

@pytest.fixture(scope="session")
def event_loop():
    """Event loop para testes assíncronos."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

# ===================================================================================================== #
#                                        FIXTURES DE CLEANUP                                          #
# ===================================================================================================== #

@pytest.fixture(autouse=True)
def cleanup_test_environment():
    """Limpeza automática do ambiente de teste."""
    # Setup
    yield
    # Teardown - limpeza após cada teste
    # Limpar variáveis de ambiente de teste se necessário
    pass

@pytest.fixture
def test_file_cleanup():
    """Gerenciador para limpeza de arquivos de teste."""
    created_files = []
    
    def add_file(filepath):
        created_files.append(filepath)
        return filepath
    
    yield add_file
    
    # Cleanup
    for filepath in created_files:
        try:
            if os.path.exists(filepath):
                os.unlink(filepath)
        except Exception:
            pass  # Ignorar erros de limpeza 