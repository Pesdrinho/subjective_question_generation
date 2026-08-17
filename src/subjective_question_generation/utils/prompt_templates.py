"""
Módulo de PromptTemplates do Langchain para geração de questões jurídicas.

Este módulo fornece funções para criar PromptTemplates configurados
para cada etapa do fluxo de geração de questões, garantindo:
- Validação automática de variáveis
- Documentação explícita de inputs
- Melhor rastreamento de erros
"""

from typing import Dict, List

from langchain_core.prompts import PromptTemplate
from loguru import logger


def criar_prompt_texto_apoio(template_str: str) -> PromptTemplate:
    """
    Cria PromptTemplate para geração de texto de apoio.
    
    Args:
        template_str: String do template com placeholders
        
    Returns:
        PromptTemplate configurado
    """
    return PromptTemplate(
        input_variables=["disciplina", "numero_perguntas", "numero_quesitos_variaveis"],
        template=template_str
    )


def criar_prompt_perguntas(template_str: str) -> PromptTemplate:
    """
    Cria PromptTemplate para geração de perguntas.
    
    IMPORTANTE: Perguntas devem ser baseadas no texto de apoio já gerado.
    
    Args:
        template_str: String do template com placeholders
        
    Returns:
        PromptTemplate configurado
    """
    return PromptTemplate(
        input_variables=["disciplina", "texto_apoio", "numero_perguntas"],
        template=template_str
    )


def criar_prompt_padrao_resposta(template_str: str) -> PromptTemplate:
    """
    Cria PromptTemplate para geração de padrão de resposta.
    
    Args:
        template_str: String do template com placeholders
        
    Returns:
        PromptTemplate configurado
    """
    return PromptTemplate(
        input_variables=["disciplina", "texto_apoio", "perguntas", "numero_perguntas", "numero_quesitos_variaveis"],
        template=template_str
    )


def criar_prompt_quesitos_variaveis(template_str: str) -> PromptTemplate:
    """
    Cria PromptTemplate para geração de quesitos variáveis.
    
    Args:
        template_str: String do template com placeholders
        
    Returns:
        PromptTemplate configurado
    """
    return PromptTemplate(
        input_variables=["disciplina", "padrao_resposta", "numero_perguntas", "numero_quesitos_variaveis"],
        template=template_str
    )


def validar_variaveis_template(
    template: PromptTemplate,
    variaveis_disponiveis: Dict[str, any]
) -> tuple[bool, List[str]]:
    """
    Valida se todas as variáveis do template estão disponíveis.
    
    Args:
        template: PromptTemplate a validar
        variaveis_disponiveis: Dict com variáveis disponíveis
        
    Returns:
        Tuple (valido: bool, variaveis_faltando: List[str])
    """
    variaveis_faltando = []
    
    for var in template.input_variables:
        if var not in variaveis_disponiveis:
            variaveis_faltando.append(var)
    
    valido = len(variaveis_faltando) == 0
    
    if not valido:
        logger.error(f"❌ Variáveis faltando no template: {variaveis_faltando}")
        logger.debug(f"🔍 Variáveis disponíveis: {list(variaveis_disponiveis.keys())}")
    
    return valido, variaveis_faltando


def formatar_prompt_com_validacao(
    template: any,  # Pode ser PromptTemplate ou dict (após serialização)
    variaveis: Dict[str, any],
    etapa: str
) -> str:
    """
    Formata prompt com validação de variáveis.
    
    Args:
        template: PromptTemplate a formatar (ou dict se foi serializado)
        variaveis: Dict com variáveis para interpolação
        etapa: Nome da etapa (para logs)
        
    Returns:
        String formatada do prompt
        
    Raises:
        ValueError: Se variáveis obrigatórias estiverem faltando
    """
    logger.debug(f"🔍 [{etapa}] Validando variáveis do template...")
    
    # Se template é um dict (serializado), reconstruir PromptTemplate
    if isinstance(template, dict):
        logger.debug(f"🔧 [{etapa}] Template foi serializado, reconstruindo...")
        template = PromptTemplate(
            input_variables=template.get("input_variables", []),
            template=template.get("template", "")
        )
    
    valido, variaveis_faltando = validar_variaveis_template(template, variaveis)
    
    if not valido:
        erro = f"Variáveis obrigatórias faltando na etapa {etapa}: {variaveis_faltando}"
        logger.error(f"❌ {erro}")
        raise ValueError(erro)
    
    logger.debug(f"✅ [{etapa}] Todas as variáveis estão disponíveis")
    
    try:
        prompt_formatado = template.format(**variaveis)
        logger.debug(f"✅ [{etapa}] Prompt formatado com sucesso ({len(prompt_formatado)} chars)")
        return prompt_formatado
    except Exception as e:
        logger.error(f"❌ [{etapa}] Erro ao formatar prompt: {e}")
        raise

