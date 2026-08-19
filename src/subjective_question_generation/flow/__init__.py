"""
Sistema de Fluxo para geração de questões jurídicas.

VERSÃO 2.0 - LangGraph Puro
- Removido CrewAI Flow
- Implementação LangGraph simplificada e limpa
- Função única run_flow em questao_flow.py
"""

from .questao_flow import arun_flow, get_questao_graph, run_flow

__all__ = [
    "arun_flow",         # Forma primitiva (assíncrona)
    "get_questao_graph", # Para casos especiais
    "run_flow"           # Fachada síncrona
]