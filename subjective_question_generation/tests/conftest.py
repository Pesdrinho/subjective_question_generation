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

from src.subjective_question_generation.models.base import (
    TipoQuestao, TipoPeca, QuesitoCriterio, QuesitosFixos, 
    PerguntaComResposta, ReferenciaLegal
)
from src.subjective_question_generation.models.flow_models import (
    FlowInput, FlowState, FlowOutput, FlowMetadata, ExecutionStep, ExecutionStatus, CrewType
)
from src.subjective_question_generation.models.crew_outputs import (
    QuestionCrewOutput, AnswerCrewOutput, FormatterCrewOutput
)
from src.subjective_question_generation.models.final_output import QuestaoJuridica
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
    """Pergunta com resposta de exemplo."""
    return PerguntaComResposta(
        pergunta="Explique o princípio da legalidade no direito administrativo.",
        padrao_resposta="O princípio da legalidade determina que a administração pública só pode atuar conforme previsto em lei, limitando o poder discricionário e garantindo segurança jurídica aos administrados.",
        sugestao_resposta="A resposta deve abordar: conceito de legalidade, aplicação prática, limitações ao poder administrativo e exemplos jurisprudenciais."
    )

@pytest.fixture
def referencia_legal_sample():
    """Referência legal de exemplo."""
    return ReferenciaLegal(
        tipo="Constituição Federal",
        numero="1988",
        ano="1988",
        artigo="37",
        descricao="A administração pública direta e indireta obedecerá aos princípios de legalidade, impessoalidade, moralidade, publicidade e eficiência",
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
        texto_apoio="A Constituição Federal de 1988 estabelece os princípios fundamentais que devem nortear a administração pública brasileira. Estes princípios encontram-se expressos no artigo 37, caput, e constituem diretrizes obrigatórias para toda a atividade administrativa, seja ela desenvolvida pela administração direta ou indireta. O respeito a esses princípios é essencial para garantir a legitimidade e a eficácia da atuação estatal.",
        tipo_texto_apoio="texto doutrinário",
        perguntas=["Explique o princípio da legalidade no direito administrativo."],
        perguntas_com_respostas=[pergunta_com_resposta_sample],
        padrao_resposta_geral="O princípio da legalidade no direito administrativo determina que a administração pública só pode atuar quando houver previsão legal específica, diferentemente dos particulares que podem fazer tudo que não está proibido. Este princípio garante segurança jurídica e limita o poder discricionário da administração.",
        topicos_avaliacao=[],
        referencias_legais=[referencia_legal_sample],
        fontes_consultadas=["Doutrina de Direito Administrativo", "Jurisprudência do STF"],
        quesitos_fixos=quesitos_fixos_sample,
        quesitos_especificos=[],
        nivel_complexidade="intermediário",
        score_qualidade=0.85,
        cobertura_topicos=0.90,
        data_geracao=datetime.now(),
        versao_sistema="1.0.0",
        tempo_geracao=45.2,
        tokens_utilizados=1250,
        validacao_estrutural=True,
        pontos_melhoria=[]
    )

@pytest.fixture
def questao_juridica_parecer(pergunta_com_resposta_sample, quesitos_fixos_sample, referencia_legal_sample):
    """Questão jurídica completa tipo PARECER."""
    perguntas_parecer = [
        PerguntaComResposta(
            pergunta="Analise a constitucionalidade da lei em questão.",
            padrao_resposta="A análise deve considerar os princípios constitucionais aplicáveis...",
            sugestao_resposta="Estruture a análise em: controle de constitucionalidade, princípios violados, precedentes."
        ),
        PerguntaComResposta(
            pergunta="Qual o posicionamento doutrinário predominante?",
            padrao_resposta="A doutrina majoritária entende que...",
            sugestao_resposta="Cite autores relevantes e posições divergentes."
        ),
        PerguntaComResposta(
            pergunta="Como proceder diante do caso concreto?",
            padrao_resposta="Recomenda-se a adoção das seguintes medidas...",
            sugestao_resposta="Apresente soluções práticas e fundamentadas."
        )
    ]
    
    return QuestaoJuridica(
        id_questao="quest-parecer-12345",
        id_materia="MAT-002",
        disciplina="Direito Constitucional",
        texto_apoio="O Ministério Público Federal consulta sobre a constitucionalidade de lei municipal que restringe o direito de manifestação em locais públicos. A norma estabelece procedimentos específicos para autorização prévia de manifestações, suscitando questões sobre liberdade de expressão e competência legislativa municipal. O caso envolve conflitos entre segurança pública e direitos fundamentais, exigindo análise aprofundada dos princípios constitucionais aplicáveis.",
        tipo_texto_apoio="situação hipotética",
        perguntas=[
            "Analise a constitucionalidade da lei em questão.",
            "Qual o posicionamento doutrinário predominante?",
            "Como proceder diante do caso concreto?"
        ],
        perguntas_com_respostas=perguntas_parecer,
        padrao_resposta_geral="O parecer deve abordar sistematicamente: 1) análise de constitucionalidade formal e material; 2) exame da competência legislativa; 3) ponderação entre direitos fundamentais e segurança pública; 4) precedentes jurisprudenciais; 5) conclusão fundamentada com recomendações práticas.",
        topicos_avaliacao=[],
        referencias_legais=[referencia_legal_sample],
        fontes_consultadas=["Jurisprudência constitucional", "Doutrina especializada"],
        quesitos_fixos=quesitos_fixos_sample,
        quesitos_especificos=[],
        nivel_complexidade="avançado",
        score_qualidade=0.92,
        cobertura_topicos=0.95,
        data_geracao=datetime.now(),
        versao_sistema="1.0.0",
        tempo_geracao=75.8,
        tokens_utilizados=2150,
        validacao_estrutural=True,
        pontos_melhoria=[]
    )

@pytest.fixture
def questao_juridica_peca(quesitos_fixos_sample, referencia_legal_sample):
    """Questão jurídica completa tipo PEÇA."""
    pergunta_peca = PerguntaComResposta(
        pergunta="Elabore contestação fundamentada contra a ação de cobrança, destacando os vícios processuais e materiais identificados.",
        padrao_resposta="A contestação deve arguir preliminarmente a incompetência do juízo e ausência de documentos essenciais, e no mérito impugnar o valor cobrado e a prescrição...",
        sugestao_resposta="Estruture a peça em: preliminares processuais, impugnação ao valor da causa, mérito (prescrição, quitação), pedidos."
    )
    
    return QuestaoJuridica(
        id_questao="quest-peca-12345",
        id_materia="MAT-003",
        disciplina="Direito Processual Civil",
        texto_apoio="João da Silva foi citado em ação de cobrança movida pelo Banco ABC S.A., que cobra R$ 50.000,00 referentes a contrato de empréstimo supostamente firmado em 2018. O banco juntou apenas cópia simples do contrato, sem reconhecimento de firma. João alega que quitou a dívida em 2020 mediante depósito bancário, mas perdeu o comprovante. Ademais, entende que a ação foi proposta no foro incorreto, pois o contrato estabelece foro de eleição em cidade diversa da demanda.",
        tipo_texto_apoio="situação hipotética",
        perguntas=["Elabore contestação fundamentada contra a ação de cobrança, destacando os vícios processuais e materiais identificados."],
        perguntas_com_respostas=[pergunta_peca],
        padrao_resposta_geral="A estratégia defensiva deve priorizar: 1) preliminares de incompetência relativa e ausência de documento essencial; 2) impugnação ao valor da causa; 3) defesa de mérito baseada na quitação e prescrição intercorrente; 4) pedido de inversão do ônus da prova; 5) requerimentos processuais adequados.",
        topicos_avaliacao=[],
        referencias_legais=[referencia_legal_sample],
        fontes_consultadas=["Jurisprudência processual", "Doutrina de processo civil"],
        quesitos_fixos=quesitos_fixos_sample,
        quesitos_especificos=[],
        nivel_complexidade="intermediário",
        score_qualidade=0.88,
        cobertura_topicos=0.85,
        data_geracao=datetime.now(),
        versao_sistema="1.0.0",
        tempo_geracao=62.3,
        tokens_utilizados=1850,
        validacao_estrutural=True,
        pontos_melhoria=["Maior detalhamento dos aspectos probatórios"]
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