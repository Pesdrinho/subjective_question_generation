"""
Etapas do fluxo de geração de questões jurídicas.

Cada etapa é uma função independente que recebe o estado,
realiza uma operação específica e retorna os dados modificados.
"""

from .avaliar_gates import avaliar_gates
from .carregar_inputs import carregar_inputs
from .formatar_questao import formatar_questao
from .gerar_explicacao_espelho import gerar_explicacao_espelho
from .gerar_perguntas import gerar_perguntas
from .gerar_quesitos import gerar_quesitos
from .gerar_resposta import gerar_resposta
from .gerar_texto_apoio import gerar_texto_apoio
from .preparar_contexto import preparar_contexto_geracao
from .realizar_pesquisa import realizar_pesquisa
from .selecionar_prompts import selecionar_prompts
from .verificar_legislacao import verificar_legislacao_citada

__all__ = [
    "avaliar_gates",
    "carregar_inputs",
    "formatar_questao",
    "gerar_explicacao_espelho",
    "gerar_perguntas",
    "gerar_quesitos",
    "gerar_resposta",
    "gerar_texto_apoio",
    "preparar_contexto_geracao",
    "realizar_pesquisa",
    "selecionar_prompts",
    "verificar_legislacao_citada",
]