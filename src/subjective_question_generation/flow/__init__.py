"""
Sistema de Fluxo para geração de questões jurídicas.

VERSÃO 2.0 - LangGraph Puro
- Removido CrewAI Flow
- Implementação LangGraph simplificada e limpa
- Função única run_flow em questao_flow.py
"""

from .flow_manager import FlowManager
from .questao_flow import get_questao_graph, run_flow

__all__ = [
    "FlowManager",        # Compatibilidade legada
    "get_questao_graph", # Para casos especiais
    "run_flow"          # FUNÇÃO PRINCIPAL (usar esta)
]