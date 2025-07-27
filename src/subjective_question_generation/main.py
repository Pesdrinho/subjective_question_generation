"""
Ponto de entrada principal modernizado do sistema de geração de questões jurídicas.

Este módulo fornece a interface principal para executar o sistema
usando FlowManager unificado.
"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime

from .models import FlowInput, FlowOutput
from .flow_executor import run_flow
from .flow import FlowManager

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ===================================================================================================== #
#                                    INTERFACE UNIFICADA                                               #
# ===================================================================================================== #

def executar_fluxo_principal(flow_input: FlowInput) -> FlowOutput:
    """
    Executa o fluxo principal de geração de questões jurídicas.
    
    Args:
        flow_input: Dados de entrada com disciplina e configurações
        
    Returns:
        Resultado da execução com questão gerada
    """
    logger.info(f"🚀 INICIANDO GERAÇÃO DE QUESTÃO")
    logger.info(f"📚 Disciplina: {flow_input.disciplina}")
    logger.info(f"📋 Tipo de questão: {flow_input.tipo_questao.value.upper()}")
    if flow_input.tipo_peca:
        logger.info(f"⚖️  Tipo de peça: {flow_input.tipo_peca.value}")
    logger.info(f"🔢 Número de perguntas: {flow_input.numero_perguntas}")
    logger.info(f"🏭 Ambiente: {flow_input.environment}")
    
    start_time = datetime.now()
    
    try:
        # Executar usando run_flow (função unificada)
        logger.info("🔗 Executando via run_flow (função unificada)...")
        resultado = run_flow(flow_input)
        
        # Log final
        execution_time = (datetime.now() - start_time).total_seconds()
        logger.info(f"✅ EXECUÇÃO COMPLETA EM {execution_time:.2f}s")
        logger.info(f"📋 Status: {resultado.status}")
        logger.info(f"💬 Mensagem: {resultado.mensagem}")
        
        return resultado
        
    except Exception as e:
        error_msg = f"Erro na execução: {str(e)}"
        logger.error(error_msg)
        
        # Criar output de erro
        return FlowOutput(
            questao_gerada={"erro": error_msg},
            tempo_execucao=0.0,
            status="error",
            mensagem=error_msg,
            arquivo_salvo=""
        )

# ===================================================================================================== #
#                              INTERFACE SIMPLIFICADA PARA PAYLOADS                                    #
# ===================================================================================================== #

def executar_fluxo_por_payload(payload: Dict[str, Any]) -> FlowOutput:
    """
    Executa o fluxo usando payload genérico (ideal para API).
    
    Args:
        payload: Payload com parâmetros variáveis
        
    Returns:
        FlowOutput: Resultado padronizado da execução
    """
    logger.info("🔗 EXECUTANDO FLUXO POR PAYLOAD")
    
    try:
        # Executar usando run_flow (função unificada)
        return run_flow(payload)
        
    except Exception as e:
        error_msg = f"Erro na execução por payload: {str(e)}"
        logger.error(error_msg)
        
        # Criar output de erro
        return FlowOutput(
            questao_gerada={"erro": error_msg},
            tempo_execucao=0.0,
            status="error",
            mensagem=error_msg,
            arquivo_salvo=""
        ) 