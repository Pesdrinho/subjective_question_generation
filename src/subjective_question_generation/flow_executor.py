"""
Ponto único de execução para todos os fluxos.
Esta é a ÚNICA função que deve ser usada para executar workflows.

CRÍTICO: Todos os arquivos (api.py, main.py, run.py) devem usar
APENAS a função run_flow() definida neste módulo.
"""

from typing import Union, Dict, Any
import time
import asyncio
from datetime import datetime

from .models.flow_models import FlowInput, FlowOutput
from .flow.flow_manager import FlowManager
from .logging.json_logger import JSONFlowLogger
from .models.base import TipoQuestao, TipoPeca

def run_flow(flow_input: Union[FlowInput, Dict[str, Any]]) -> FlowOutput:
    """
    FUNÇÃO ÚNICA para executar qualquer fluxo do sistema.
    
    TODOS os pontos de entrada (api.py, main.py, run.py) devem 
    usar APENAS esta função para execução de workflows.
    
    Args:
        flow_input: FlowInput ou dict com parâmetros de entrada
        
    Returns:
        FlowOutput: Resultado padronizado da execução
        
    Examples:
        >>> # Via FlowInput
        >>> flow_input = FlowInput(disciplina="Direito Civil", tipo_questao=TipoQuestao.PADRAO)
        >>> resultado = run_flow(flow_input)
        
        >>> # Via dict
        >>> payload = {"disciplina": "Direito Penal", "tipo_questao": "parecer"}
        >>> resultado = run_flow(payload)
    """
    
    # Inicializar logger exclusivo para run_flow
    logger = JSONFlowLogger("run_flow")
    
    try:
        logger.log_step("flow_start", "🚀 Iniciando execução via run_flow", {
            "input_type": type(flow_input).__name__,
            "input_data": flow_input if isinstance(flow_input, dict) else flow_input.model_dump(),
            "timestamp": datetime.now().isoformat()
        })
        
        # PADRONIZAÇÃO DE ENTRADA
        if isinstance(flow_input, dict):
            # Validar e converter dict para FlowInput
            flow_input_obj = _dict_to_flow_input(flow_input)
            logger.log_step("input_conversion", "Dict convertido para FlowInput", {
                "original_keys": list(flow_input.keys()),
                "disciplina": flow_input_obj.disciplina,
                "tipo_questao": flow_input_obj.tipo_questao.value
            })
        elif isinstance(flow_input, FlowInput):
            flow_input_obj = flow_input
            logger.log_step("input_validation", "FlowInput validado", {
                "disciplina": flow_input_obj.disciplina,
                "tipo_questao": flow_input_obj.tipo_questao.value
            })
        else:
            raise ValueError(f"Tipo de entrada inválido: {type(flow_input)}. Esperado FlowInput ou dict.")
        
        # EXECUÇÃO VIA FLOW MANAGER
        logger.log_step("flow_manager_start", "Iniciando execução via FlowManager")
        
        flow_manager = FlowManager(logger=logger.get_legacy_logger())
        resultado = flow_manager.executar_fluxo(flow_input_obj)
        
        # VALIDAÇÃO DO RESULTADO
        if not isinstance(resultado, FlowOutput):
            raise ValueError(f"FlowManager retornou tipo inválido: {type(resultado)}. Esperado FlowOutput.")
        
        logger.log_step("flow_complete", "✅ Execução completa via run_flow", {
            "status": resultado.status,
            "tempo_execucao": resultado.tempo_execucao,
            "questao_gerada": resultado.questao_gerada is not None,
            "arquivo_salvo": resultado.arquivo_salvo
        })
        
        return resultado
        
    except Exception as e:
        logger.log_step("flow_error", f"❌ Erro na execução via run_flow: {str(e)}", {
            "error_type": type(e).__name__,
            "error_message": str(e)
        }, level="ERROR")
        
        # Retornar FlowOutput de erro padronizado
        return FlowOutput(
            questao_gerada={"erro": str(e)},
            tempo_execucao=0.0,
            status="error",
            mensagem=f"Erro na execução: {str(e)}",
            arquivo_salvo=""
        )

def _dict_to_flow_input(data: Dict[str, Any]) -> FlowInput:
    """
    Converte dict para FlowInput com validação.
    
    Args:
        data: Dicionário com dados de entrada
        
    Returns:
        FlowInput validado
    """
    # Converter strings de enum para enums
    if 'tipo_questao' in data and isinstance(data['tipo_questao'], str):
        data['tipo_questao'] = TipoQuestao(data['tipo_questao'])
    
    if 'tipo_peca' in data and isinstance(data['tipo_peca'], str):
        data['tipo_peca'] = TipoPeca(data['tipo_peca'])
    
    # Criar FlowInput com validação Pydantic
    return FlowInput(**data)

# FUNÇÃO ASYNC PARA COMPATIBILIDADE
async def run_flow_async(flow_input: Union[FlowInput, Dict[str, Any]]) -> FlowOutput:
    """
    Versão assíncrona da run_flow para compatibilidade com código async.
    
    Args:
        flow_input: FlowInput ou dict com parâmetros
        
    Returns:
        FlowOutput: Resultado da execução
    """
    # Executar run_flow em thread separada para não bloquear event loop
    loop = asyncio.get_event_loop()
    resultado = await loop.run_in_executor(None, run_flow, flow_input)
    return resultado 