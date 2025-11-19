"""
Etapa: Selecionar Prompts e Quesitos

LÓGICA UNIFICADA E MODULAR para carregar:
- Prompts (4 tipos: texto_apoio, perguntas, resposta, quesitos)
- Quesitos fixos específicos
- Baseado no tipo de questão (padrao, parecer, peca + tipo_peca)
"""

import yaml
from pathlib import Path
from loguru import logger
from typing import Dict, Any, Tuple

from ...models.schemas import FlowState, TipoQuestao, TipoPeca
from ...question_config.prompt_selector import prompt_selector


def selecionar_prompts(state: FlowState, log_results: bool = True) -> None:
    """
    FUNÇÃO UNIFICADA: Carrega TODOS os dados de configuração baseado no tipo de questão.
    
    Lógica simples:
    1. Detecta tipo de questão (padrao, parecer, peca)
    2. Usa PromptSelector para carregar prompts e quesitos
    3. Salva tudo no state de forma organizada
    
    Args:
        state: Estado do fluxo LangGraph
        log_results: Se deve fazer log dos resultados
    """
    
    if log_results:
        logger.info("🔄 ETAPA: Selecionar Prompts e Quesitos")
    
    try:
        # Obter dados da questão
        tipo_questao = state.tipo_questao
        tipo_peca = state.tipo_peca
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            logger.info(f"  📋 Tipo Questão: {tipo_questao.value}")
            if tipo_peca:
                logger.info(f"  ⚖️ Tipo Peça: {tipo_peca.value}")
            else:
                logger.info(f"  ⚖️ Tipo Peça: N/A (questão genérica)")
        
        # 1. CARREGAR PROMPTS usando o PromptSelector reconstruído
        if log_results:
            logger.info("🔍 Carregando configuração de prompts...")
        
        config = prompt_selector.obter_prompts_completos(tipo_questao, tipo_peca)
        
        # 2. CARREGAR QUESITOS FIXOS usando o PromptSelector
        if log_results:
            logger.info("📋 Carregando quesitos fixos...")
        
        quesitos_fixos_dict, quesitos_especificos_list = prompt_selector.obter_quesitos_fixos(
            tipo_questao, tipo_peca
        )
        
        # 3. SALVAR TUDO NO STATE de forma organizada
        # Armazenar a config completa (contém templates e metadados)
        state.prompts = config  
        state.numero_perguntas = config["numero_perguntas"]
        state.numero_quesitos_variaveis = config["numero_quesitos_variaveis"]
        state.quesitos_fixos_config = {"quesitos_fixos": quesitos_fixos_dict}
        state.current_step = "prompts_selected"
        
        if log_results:
            logger.info("✅ SAÍDA: Configuração carregada com sucesso")
            logger.info("📋 PROMPT TEMPLATES CARREGADOS:")
            templates = config.get("templates", {})
            for prompt_name, prompt_template in templates.items():
                logger.info(f"  • {prompt_name}: PromptTemplate")
                logger.debug(f"    Input variables: {prompt_template.input_variables}")
            
            logger.info("🔢 CONFIGURAÇÕES NUMÉRICAS:")
            logger.info(f"  • Número de perguntas: {state.numero_perguntas}")
            logger.info(f"  • Número de quesitos variáveis: {state.numero_quesitos_variaveis}")
            
            logger.info("📊 QUESITOS CARREGADOS:")
            logger.info(f"  • Quesitos fixos: {len(quesitos_fixos_dict)} tipos")
            logger.info(f"  • Quesitos específicos: {len(quesitos_especificos_list)} itens")
            
            logger.info("💾 STATE ATUALIZADO:")
            logger.info("  ✅ prompts (config com templates)")
            logger.info("  ✅ numero_perguntas")
            logger.info("  ✅ numero_quesitos_variaveis")
            logger.info("  ✅ quesitos_fixos_config (dados do YAML)")
            logger.info("  ✅ current_step = prompts_selected")
        
        # ✅ FUNÇÃO NÃO RETORNA NADA - MODIFICA O STATE DIRETAMENTE
        
    except Exception as e:
        logger.error(f"❌ Erro ao selecionar prompts: {e}")
        raise


def _validar_prompts_carregados(prompts: Dict[str, str]) -> bool:
    """
    Valida se todos os prompts essenciais foram carregados.
    
    Args:
        prompts: Dicionário com prompts carregados
        
    Returns:
        True se válidos, False caso contrário
    """
    prompts_essenciais = [
        "gerar_texto_apoio",
        "gerar_perguntas", 
        "gerar_padrao_resposta",
        "gerar_quesitos_variaveis"
    ]
    
    for prompt_name in prompts_essenciais:
        if prompt_name not in prompts or not prompts[prompt_name].strip():
            logger.error(f"❌ Prompt essencial não encontrado ou vazio: {prompt_name}")
            return False
    
    logger.info("✅ Todos os prompts essenciais foram validados")
    return True


def _validar_quesitos_carregados(quesitos_dict: Dict[str, Any]) -> bool:
    """
    Valida estrutura mínima dos quesitos fixos carregados.
    
    Args:
        quesitos_dict: Dicionário com quesitos carregados
        
    Returns:
        True se válidos, False caso contrário
    """
    if not quesitos_dict:
        logger.error("❌ Nenhum quesito fixo carregado do YAML")
        return False
    
    for nome, criterios in quesitos_dict.items():
        if not isinstance(criterios, dict):
            logger.error(f"❌ Estrutura inválida para o quesito fixo '{nome}' (esperado dict)")
            return False
        
        if "conceito_0" not in criterios or "conceito_1" not in criterios:
            logger.warning(
                f"⚠️ Quesito '{nome}' sem conceitos mínimos definidos (conceito_0/conceito_1)"
            )
    
    logger.info(f"✅ {len(quesitos_dict)} quesitos fixos carregados com estrutura válida")
    return True


def obter_prompt_para_etapa(state: FlowState, nome_etapa: str) -> str:
    """
    Função auxiliar para obter prompt específico de uma etapa.
    
    Args:
        state: Estado do fluxo
        nome_etapa: Nome da etapa (gerar_texto_apoio, etc.)
        
    Returns:
        Prompt da etapa solicitada
    """
    prompts = state.prompts or {}
    
    if nome_etapa not in prompts:
        logger.error(f"❌ Prompt não encontrado para etapa: {nome_etapa}")
        raise ValueError(f"Prompt não configurado para: {nome_etapa}")
    
    return prompts[nome_etapa] 