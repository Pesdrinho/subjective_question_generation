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

from src.subjective_question_generation.models.schemas import (
    TipoQuestao, TipoPeca, QuesitoCriterio
)
from src.subjective_question_generation.models.schemas import (
    FlowInput, FlowState
)
from src.subjective_question_generation.models.schemas import (
    QuestionCrewOutput, AnswerCrewOutput
    # FormatterCrewOutput REMOVIDO - substituído por formatação determinística
)
from src.subjective_question_generation.models.schemas import QuestaoJuridica
from src.subjective_question_generation.utils.crew_helpers import CrewConfigLoader
from src.subjective_question_generation.utils.state_validators import FlowStateValidator
from src.subjective_question_generation.flow.flow_manager import FlowManager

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


# ===================================================================================================== #
#                                        FIXTURES DE FLOW INPUT                                        #
# ===================================================================================================== #

@pytest.fixture
def flow_input_padrao():
    """FlowInput para questão padrão."""
    return FlowInput(
        disciplina="Direito Constitucional",
        tipo_questao=TipoQuestao.PADRAO,
        numero_perguntas=2
    )

@pytest.fixture
def flow_input_parecer():
    """FlowInput para questão parecer."""
    return FlowInput(
        disciplina="Direito Administrativo",
        tipo_questao=TipoQuestao.PARECER,
        numero_perguntas=3
    )

@pytest.fixture
def flow_input_peca():
    """FlowInput para questão peça."""
    return FlowInput(
        disciplina="Direito Processual Civil",
        tipo_questao=TipoQuestao.PECA,
        tipo_peca=TipoPeca.CONTESTACAO,
        numero_perguntas=1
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

# @pytest.fixture
# def flow_metadata_sample():
#     """Metadata de flow para testes."""
#     return FlowMetadata(
#         flow_id="test-flow-12345",
#         execution_start=datetime.now(),
#         total_tokens_used=1500,
#         success_rate=1.0,
#         environment="test"
#     )

# @pytest.fixture
# def execution_step_sample():
#     """Exemplo de execution step para testes."""
#     return ExecutionStep(
#         step_id="step-12345",
#         crew_type=CrewType.QUESTION,
#         status=ExecutionStatus.COMPLETED,
#         start_time=datetime.now(),
#         end_time=datetime.now(),
#         duration_seconds=45.2,
#         tokens_used=500
#     )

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
    completed_metadata = FlowState(
        execution_id=flow_state_initial.execution_id,
        tempo_inicio=flow_state_initial.tempo_inicio,
        current_step=flow_state_initial.current_step,
        prompts=flow_state_initial.prompts,
        quesitos_fixos_config=flow_state_initial.quesitos_fixos_config,
        contexto_pesquisa=flow_state_initial.contexto_pesquisa,
        fontes_pesquisa=flow_state_initial.fontes_pesquisa,
        texto_apoio=flow_state_initial.texto_apoio,
        tipo_texto_apoio=flow_state_initial.tipo_texto_apoio,
        perguntas=flow_state_initial.perguntas,
        padrao_resposta=flow_state_initial.padrao_resposta,
        quesitos_variaveis=flow_state_initial.quesitos_variaveis,
        questao_final=flow_state_initial.questao_final
    )
    
    return FlowState(
        state_id=flow_state_initial.state_id,
        disciplina=flow_state_initial.disciplina,
        tipo_questao=flow_state_initial.tipo_questao,
        tipo_peca=flow_state_initial.tipo_peca,
        execution_id=flow_state_initial.execution_id,
        tempo_inicio=flow_state_initial.tempo_inicio,
        current_step=flow_state_initial.current_step,
        prompts=flow_state_initial.prompts,
        quesitos_fixos_config=flow_state_initial.quesitos_fixos_config,
        contexto_pesquisa=flow_state_initial.contexto_pesquisa,
        fontes_pesquisa=flow_state_initial.fontes_pesquisa,
        texto_apoio=flow_state_initial.texto_apoio,
        tipo_texto_apoio=flow_state_initial.tipo_texto_apoio,
        perguntas=flow_state_initial.perguntas,
        padrao_resposta=flow_state_initial.padrao_resposta,
        quesitos_variaveis=flow_state_initial.quesitos_variaveis,
        questao_final=flow_state_initial.questao_final
    )

# ===================================================================================================== #
#                                        FIXTURES DE CREW OUTPUTS                                      #
# ===================================================================================================== #

@pytest.fixture
def question_crew_output_sample():
    """Exemplo de output da Question Crew."""
    return QuestionCrewOutput(
        id_materia="MAT-001",
        disciplina="Direito Constitucional",
        texto_apoio="Texto de apoio sobre direito constitucional para a questão de teste...",
        tipo_texto_apoio="situação hipotética",
        perguntas=["Explique o princípio da legalidade no direito administrativo."],
        topicos_avaliacao=[{
            "topico_principal": "Princípios constitucionais",
            "subtopicos": ["Legalidade", "Direitos fundamentais"],
            "relevancia": "alta"
        }]
    )

@pytest.fixture
def answer_crew_output_sample(referencia_legal_sample):
    """Exemplo de output da Answer Crew."""
    return AnswerCrewOutput(
        question_crew_id="test_question_123",
        padrao_resposta="O princípio da legalidade determina que a administração pública só pode atuar conforme previsto em lei, limitando o poder discricionário e garantindo segurança jurídica aos administrados."
    )

# FIXTURE REMOVIDA - FormatterCrew foi substituída por formatação determinística
# @pytest.fixture
# def formatter_crew_output_sample():
#     """Exemplo de output da Formatter Crew - REMOVIDO."""

# ===================================================================================================== #
#                                        FIXTURES DE QUESTÃO FINAL                                     #
# ===================================================================================================== #

@pytest.fixture
def questao_juridica_padrao(quesitos_fixos_sample, referencia_legal_sample):
    """Questão jurídica completa tipo PADRÃO."""
    return QuestaoJuridica(
        id_questao="quest-test-12345",
        id_materia="MAT-001",
        disciplina="Direito Constitucional",
        tipo_questao=TipoQuestao.PADRAO,
        texto_apoio="A Constituição Federal de 1988 estabelece os princípios fundamentais que devem nortear a administração pública brasileira. Estes princípios encontram-se expressos no artigo 37, caput, e constituem diretrizes obrigatórias para toda a atividade administrativa, seja ela desenvolvida pela administração direta ou indireta. O respeito a esses princípios é essencial para garantir a legitimidade e a eficácia da atuação estatal.",
        tipo_texto_apoio="texto doutrinário",
        perguntas=["Explique o princípio da legalidade no direito administrativo."],
        padrao_resposta="O princípio da legalidade no direito administrativo determina que a administração pública só pode atuar quando houver previsão legal específica, diferentemente dos particulares que podem fazer tudo que não está proibido. Este princípio garante segurança jurídica e limita o poder discricionário da administração.",
        topicos_avaliacao=[{
            "topico_principal": "Princípios administrativos",
            "subtopicos": ["Legalidade", "Discricionariedade"],
            "relevancia": "alta"
        }],
        quesitos_fixos=quesitos_fixos_sample,
        quesitos_especificos=[],
        data_geracao=datetime.now().isoformat(),
        versao_sistema="1.0.0",
        tempo_geracao=45.2,
        tokens_utilizados=1250,
        validacao_estrutural=True
    )

@pytest.fixture
def questao_juridica_parecer(quesitos_fixos_sample, referencia_legal_sample):
    """Questão jurídica completa tipo PARECER."""
    return QuestaoJuridica(
        id_questao="parecer-test-12345",
        id_materia="MAT-002",
        disciplina="Direito Administrativo",
        tipo_questao=TipoQuestao.PARECER,
        texto_apoio="O órgão consultante solicita parecer sobre a constitucionalidade de determinada lei municipal que estabelece restrições ao comércio local. A questão envolve análise dos princípios da livre iniciativa, competência municipal e proporcionalidade das medidas restritivas.",
        tipo_texto_apoio="consulta jurídica",
        perguntas=[
            "Analise a constitucionalidade da lei em questão.",
            "Qual o posicionamento doutrinário predominante?",
            "Como proceder diante do caso concreto?"
        ],
        padrao_resposta="A análise deve considerar os princípios constitucionais aplicáveis, incluindo controle de constitucionalidade, precedentes relevantes e posicionamento doutrinário predominante. Recomenda-se estruturar o parecer em relatório, fundamentação e conclusão.",
        topicos_avaliacao=[{
            "topico_principal": "Controle de constitucionalidade",
            "subtopicos": ["Competência municipal", "Livre iniciativa", "Proporcionalidade"],
            "relevancia": "muito alta"
        }],
        quesitos_fixos=quesitos_fixos_sample,
        quesitos_especificos=[],
        data_geracao=datetime.now().isoformat(),
        versao_sistema="1.0.0",
        tempo_geracao=67.8,
        tokens_utilizados=1800,
        validacao_estrutural=True
    )

@pytest.fixture
def questao_juridica_peca(quesitos_fixos_sample, referencia_legal_sample):
    """Questão jurídica completa tipo PEÇA."""
    return QuestaoJuridica(
        id_questao="peca-test-12345",
        id_materia="MAT-003",
        disciplina="Direito Processual Civil",
        tipo_questao=TipoQuestao.PECA,
        texto_apoio="João foi citado em ação de cobrança onde o autor pleiteia o pagamento de R$ 50.000,00 referentes a suposto empréstimo. João nega ter contraído qualquer empréstimo e sustenta que o documento apresentado é falso. O prazo para contestação está em curso.",
        tipo_texto_apoio="caso processual",
        perguntas=["Elabore contestação defendendo os interesses de João."],
        padrao_resposta="A contestação deve arguir preliminarmente vícios processuais se existentes, contestar o mérito negando a existência do empréstimo, questionar a autenticidade do documento e requerer a improcedência da ação. Importante incluir pedido de prova pericial grafotécnica.",
        topicos_avaliacao=[{
            "topico_principal": "Defesa processual",
            "subtopicos": ["Contestação", "Prova documental", "Perícia grafotécnica"],
            "relevancia": "alta"
        }],
        quesitos_fixos=quesitos_fixos_sample,
        quesitos_especificos=[{
            "quesito_variavel": "Estratégia de defesa processual",
            "criterios": {
                "conceito_0": "Não apresenta estratégia defensiva",
                "conceito_1": "Estratégia básica com falhas",
                "conceito_2": "Estratégia adequada",
                "conceito_3": "Estratégia bem fundamentada",
                "conceito_4": "Estratégia exemplar e completa"
            }
        }],
        data_geracao=datetime.now().isoformat(),
        versao_sistema="1.0.0",
        tempo_geracao=52.3,
        tokens_utilizados=1450,
        validacao_estrutural=True
    )

# ===================================================================================================== #
#                                        FIXTURES DE COMPONENTES                                       #
# ===================================================================================================== #

# crew_condition_checker removido - não usado mais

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

# Isolamento do cache das fontes oficiais — ver tests/conftest_rede.py.
from .conftest_rede import (  # noqa: F401,E402
    cache_de_fontes_isolado,
    sem_espera_de_retry,
)
