"""
Sistema de Fluxo para geração de questões jurídicas.

VERSÃO 2.0 - LangGraph Puro
- Removido CrewAI Flow
- Implementação LangGraph simplificada e limpa
- Função única run_flow em questao_flow.py
"""

from .questao_flow import run_flow, get_questao_graph
from .flow_manager import FlowManager

__all__ = [
    "run_flow",          # FUNÇÃO PRINCIPAL (usar esta)
    "get_questao_graph", # Para casos especiais
    "FlowManager"        # Compatibilidade legada
]