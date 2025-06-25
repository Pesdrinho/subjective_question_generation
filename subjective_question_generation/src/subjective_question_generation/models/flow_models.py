"""
Modelos para controle de fluxo e gerenciamento de estado.

Este módulo define os modelos responsáveis por controlar a execução
do fluxo, manter o estado entre etapas e gerenciar metadados.
"""

from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum
import uuid

from .crew_outputs import QuestionCrewOutput, AnswerCrewOutput
# FormatterCrewOutput REMOVIDO - substituído por formatação determinística
from .base import TipoQuestao, TipoPeca

class ExecutionStatus(str, Enum):
    """Status de execução das etapas do fluxo."""
    PENDING = "pending"
    RUNNING = "running" 
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

class CrewType(str, Enum):
    """Tipos de crew disponíveis no sistema."""
    QUESTION = "question"
    ANSWER = "answer" 
    FORMATTER = "formatter"

class ExecutionStep(BaseModel):
    """
    Modelo para representar uma etapa de execução do fluxo.
    
    Mantém registro detalhado de cada passo executado,
    incluindo timing, status e outputs.
    """
    step_id: str = Field(
        description="ID único da etapa",
        default_factory=lambda: str(uuid.uuid4())
    )
    crew_type: CrewType = Field(
        description="Tipo da crew executada nesta etapa"
    )
    status: ExecutionStatus = Field(
        description="Status atual da execução",
        default=ExecutionStatus.PENDING
    )
    
    # Timing
    start_time: Optional[datetime] = Field(
        description="Timestamp de início da execução",
        default=None
    )
    end_time: Optional[datetime] = Field(
        description="Timestamp de fim da execução",
        default=None
    )
    duration_seconds: Optional[float] = Field(
        description="Duração da execução em segundos",
        default=None
    )
    
    # Dados de entrada e saída
    input_data: Optional[Dict[str, Any]] = Field(
        description="Dados de entrada para a etapa",
        default_factory=dict
    )
    output_data: Optional[Dict[str, Any]] = Field(
        description="Dados de saída da etapa", 
        default=None
    )
    
    # Metadados de execução
    tokens_used: Optional[int] = Field(
        description="Tokens utilizados na execução",
        default=None
    )
    error_message: Optional[str] = Field(
        description="Mensagem de erro, se houver",
        default=None
    )
    retry_count: int = Field(
        description="Número de tentativas realizadas",
        default=0
    )

class FlowMetadata(BaseModel):
    """
    Metadados sobre a execução completa do fluxo.
    
    Agrupa informações sobre performance, recursos utilizados
    e métricas de qualidade.
    """
    flow_id: str = Field(
        description="ID único do fluxo",
        default_factory=lambda: str(uuid.uuid4())
    )
    execution_start: datetime = Field(
        description="Timestamp de início da execução completa",
        default_factory=datetime.now
    )
    execution_end: Optional[datetime] = Field(
        description="Timestamp de fim da execução completa",
        default=None
    )
    total_duration: Optional[float] = Field(
        description="Duração total em segundos",
        default=None
    )
    
    # Métricas de recursos
    total_tokens_used: int = Field(
        description="Total de tokens utilizados em todo o fluxo",
        default=0
    )
    estimated_cost: Optional[float] = Field(
        description="Custo estimado da execução",
        default=None
    )
    
    # Métricas de qualidade
    success_rate: float = Field(
        description="Taxa de sucesso das etapas (0.0 a 1.0)",
        default=0.0
    )
    overall_quality_score: Optional[float] = Field(
        description="Score geral de qualidade (0.0 a 1.0)",
        default=None
    )
    
    # Informações de ambiente
    environment: str = Field(
        description="Ambiente de execução (dev, test, prod)",
        default="dev"
    )
    version: str = Field(
        description="Versão do sistema",
        default="1.0.0"
    )

class FlowState(BaseModel):
    """
    Estado SIMPLIFICADO do fluxo de geração de questões.
    
    VERSÃO SIMPLIFICADA - mantém apenas dados essenciais.
    """
    # Dados essenciais
    disciplina: str = Field(description="Disciplina jurídica", default="")
    tipo_questao: TipoQuestao = Field(description="Tipo de questão", default=TipoQuestao.PADRAO)
    tipo_peca: Optional[TipoPeca] = Field(description="Tipo de peça, se aplicável", default=None)
    id_materia: str = Field(description="ID da matéria", default="")
    
    # Outputs das crews (apenas o essencial)
    question_output: Optional[QuestionCrewOutput] = Field(
        description="Output da Question Crew",
        default=None
    )
    answer_output: Optional[AnswerCrewOutput] = Field(
        description="Output da Answer Crew", 
        default=None
    )
    formatter_output: Optional[Any] = Field(
        description="Questão formatada deterministicamente",
        default=None
    )
    
    # Estado mínimo
    is_completed: bool = Field(
        description="Indica se o fluxo foi completado",
        default=False
    )
    
    # Métodos de controle de execução removidos - estado agora é simples

class FlowInput(BaseModel):
    """
    Modelo simplificado para entrada de dados no fluxo de geração de questões.
    
    Mantém apenas a disciplina como campo obrigatório, com outros parâmetros 
    fixados para otimizar a experiência de produção.
    """
    disciplina: str = Field(
        description="A disciplina jurídica para a qual gerar a questão"
    )
    tipo_questao: TipoQuestao = Field(
        description="Tipo de questão a ser gerada.",
        default=TipoQuestao.PADRAO
    )
    tipo_peca: Optional[TipoPeca] = Field(
        description="Tipo específico de peça processual, obrigatório se tipo_questao for 'PECA'.",
        default=None
    )
    
    # Campos fixos otimizados para produção
    numero_perguntas: int = Field(
        description="Número fixo de perguntas para produção",
        default=2
    )
    environment: str = Field(
        description="Ambiente fixo para produção",
        default="prod"
    )
    
    # Campos internos gerados automaticamente
    id_materia: Optional[str] = Field(
        description="ID da matéria, preenchido automaticamente",
        default=None
    )
    custom_instructions: Optional[str] = Field(
        description="Instruções customizadas",
        default=None
    )
    incluir_jurisprudencia: bool = Field(
        description="Incluir referências jurisprudenciais",
        default=False
    )
    request_id: Optional[str] = Field(
        description="ID da requisição (para tracking)",
        default=None
    )

class FlowOutput(BaseModel):
    """
    Modelo para saída de dados do fluxo de geração de questões.
    
    Encapsula o resultado final junto com metadados
    da execução completa.
    """
    # Resultado principal
    questao: Optional[Any] = Field(  # Será QuestaoJuridica após importação circular
        description="A questão jurídica gerada completa",
        default=None
    )
    
    # Metadados de execução
    flow_metadata: FlowMetadata = Field(
        description="Metadados completos da execução"
    )
    estado_final: FlowState = Field(
        description="Estado final do fluxo com todo o histórico"
    )
    
    # Informações de resultado
    status: str = Field(
        description="Status da operação: 'success', 'partial_success' ou 'error'"
    )
    arquivo_salvo: Optional[str] = Field(
        description="Caminho onde o arquivo JSON foi salvo",
        default=None
    )
    mensagem: Optional[str] = Field(
        description="Mensagem adicional sobre o resultado",
        default=None
    )
    
    # Métricas de qualidade
    quality_metrics: Dict[str, float] = Field(
        description="Métricas de qualidade da questão gerada",
        default_factory=dict
    ) 