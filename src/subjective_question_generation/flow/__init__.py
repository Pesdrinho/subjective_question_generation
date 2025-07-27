"""
Sistema de Flows para geração de questões jurídicas.

ATUALIZADO: Agora usa LangGraph agents internamente,
mas mantém interface CrewAI Flows.
"""

from .flow_manager import FlowManager
from .questao_flow import QuestaoFlow

__all__ = [
    "FlowManager",
    "QuestaoFlow"
]