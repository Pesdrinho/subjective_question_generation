"""
Modelos principais do sistema de geração de questões jurídicas.

Este módulo centraliza todos os modelos de dados usados no sistema,
incluindo inputs, outputs, estados e estruturas de dados finais.
"""

# Modelos base e enums
from .base import (
    TipoQuestao,
    TipoPeca,
    TopicoAvaliacao,
    QuesitoCriterio,
    QuesitosFixos
)

# Outputs das crews
from .crew_outputs import (
    QuestionCrewOutput,
    AnswerCrewOutput
)

# Flow models simplificados
from .flow_models import (
    FlowInput,
    FlowOutput
)

# Final output
from .final_output import (
    QuestaoJuridica,
    gerar_id_questao_deterministico
)

# Exports principais
__all__ = [
    # Base
    'TipoQuestao',
    'TipoPeca', 
    'TopicoAvaliacao',
    'QuesitoCriterio',
    'QuesitosFixos',
    
    # Crew outputs
    'QuestionCrewOutput',
    'AnswerCrewOutput',
    
    # Flow models
    'FlowInput',
    'FlowOutput',
    
    # Final output
    'QuestaoJuridica',
    'gerar_id_questao_deterministico'
] 