"""
Sistema de Geração de Questões Jurídicas para Concursos Públicos.

Este pacote fornece um sistema completo para geração, formatação e 
armazenamento de questões jurídicas para provas orais de concursos públicos.
"""

# Exportar classes e funções principais do sistema refatorado
from .models.flow_models import FlowInput, FlowOutput
from .models.final_output import QuestaoJuridica
from .main import executar_fluxo_principal

# NOVOS IMPORTS - Agentes LangGraph (substituem crews)
from .langgraph_agents import QuestionAgent, AnswerAgent, LangGraphAgentFactory

# NOVO IMPORT - Função unificada run_flow
from .flow_executor import run_flow, run_flow_async

# Versão do pacote
__version__ = '2.0.0'

# Exportações atualizadas
__all__ = [
    # Modelos principais
    'FlowInput',
    'FlowOutput', 
    'QuestaoJuridica',
    
    # Função principal legada (compatibilidade)
    'executar_fluxo_principal',
    
    # NOVOS EXPORTS - Agentes LangGraph
    'QuestionAgent',
    'AnswerAgent', 
    'LangGraphAgentFactory',
    
    # NOVOS EXPORTS - Função unificada
    'run_flow',
    'run_flow_async'
]



