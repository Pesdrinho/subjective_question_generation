"""
Módulo de modelos organizados para o sistema de geração de questões jurídicas.

Este módulo contém todos os modelos Pydantic organizados por responsabilidade:
- base: Modelos fundamentais e quesitos
- crew_outputs: Outputs específicos de cada crew
- flow_models: Modelos para controle de fluxo e estado
- final_output: Modelo de saída final do sistema
"""

from .base import (
    TipoQuestao,
    TipoPeca,
    QuesitoCriterio,
    QuesitosFixos,
    QuesitoPergunta,
    ReferenciaLegal,
    TopicoAvaliacao
)

from .crew_outputs import (
    QuestionCrewOutput,
    AnswerCrewOutput
    # FormatterCrewOutput REMOVIDO - substituído por formatação determinística
)

from .flow_models import (
    FlowState,
    FlowInput,
    FlowOutput,
    FlowMetadata,
    ExecutionStep
)

from .final_output import (
    QuestaoJuridica,
    gerar_id_questao_deterministico
)

__all__ = [
    # Base models
    "TipoQuestao",
    "TipoPeca",
    "QuesitoCriterio",
    "QuesitosFixos", 
    "QuesitoPergunta",
    "ReferenciaLegal",
    "TopicoAvaliacao",
    
        # Crew outputs
    "QuestionCrewOutput",
    "AnswerCrewOutput",
    # "FormatterCrewOutput", # REMOVIDO - formatação determinística
    
    # Flow models
    "FlowState",
    "FlowInput",
    "FlowOutput",
    "FlowMetadata",
    "ExecutionStep",
    
    # Final output
    "QuestaoJuridica",
    "gerar_id_questao_deterministico"
] 