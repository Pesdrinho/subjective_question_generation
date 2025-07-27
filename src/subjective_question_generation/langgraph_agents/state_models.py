"""
Modelos de estado para LangGraph.
Mantém compatibilidade total com modelos Pydantic existentes.
"""

from typing import TypedDict, Annotated, List, Dict, Any, Optional
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage

# Imports dos modelos existentes (PRESERVADOS EXATOS)
from ..models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput
from ..models.base import TipoQuestao, TipoPeca

class LangGraphState(TypedDict):
    """
    Estado do LangGraph mantendo compatibilidade com modelos Pydantic existentes.
    
    CRÍTICO: Todos os campos que correspondem aos outputs das crews antigas
    devem manter EXATAMENTE os mesmos tipos Pydantic.
    """
    # Dados de entrada (FlowInput preservado)
    disciplina: str
    tipo_questao: TipoQuestao  # ← MANTIDO EXATO
    tipo_peca: Optional[TipoPeca]        # ← MANTIDO EXATO
    numero_perguntas: int
    environment: str
    
    # Mensagens LangGraph
    messages: Annotated[List[BaseMessage], add_messages]
    
    # Outputs das "crews" (agora agents) - MANTIDOS EXATOS
    question_output: Optional[QuestionCrewOutput]  # ← MANTIDO EXATO
    answer_output: Optional[AnswerCrewOutput]      # ← MANTIDO EXATO
    
    # Prompts selecionados (preservando question_config)
    prompts_selecionados: Dict[str, str]
    
    # Estado do fluxo
    current_step: str
    quesitos_variaveis: List[Dict[str, str]]
    
    # Metadados de execução
    execution_id: str
    step_count: int
    tempo_inicio: float 