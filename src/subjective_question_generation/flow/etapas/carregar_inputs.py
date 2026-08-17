"""
Etapa: Carregar Inputs

Converte FlowInput para FlowState e inicializa metadados básicos do fluxo.
"""

import time
import uuid

from loguru import logger

from ...models.schemas import FlowInput, FlowState


def carregar_inputs(state: FlowState, flow_input: FlowInput = None, log_results: bool = True) -> None:
    """
    Carrega os dados de entrada do FlowInput para o FlowState.
    
    Args:
        state: Estado do fluxo LangGraph
        flow_input: Dados de entrada (se None, usa dados já no state)
        log_results: Se deve fazer log dos resultados
    """
    
    if log_results:
        logger.info("🔄 ETAPA: Carregar Inputs")
    
    try:
        # Se flow_input foi fornecido, usar seus dados
        if flow_input:
            state.disciplina = flow_input.disciplina
            state.tipo_questao = flow_input.tipo_questao
            state.tipo_peca = flow_input.tipo_peca
        
        # Inicializar metadados do fluxo
        if not hasattr(state, 'execution_id') or not state.execution_id:
            state.execution_id = str(uuid.uuid4())[:8]
        if not hasattr(state, 'tempo_inicio') or not state.tempo_inicio:
            state.tempo_inicio = time.time()
        if not hasattr(state, 'current_step') or not state.current_step:
            state.current_step = "inputs_loaded"
        
        # Inicializar campos opcionais vazios se não existirem
        if not hasattr(state, 'prompts') or state.prompts is None:
            state.prompts = {}
        if not hasattr(state, 'quesitos_fixos_config') or state.quesitos_fixos_config is None:
            state.quesitos_fixos_config = {}
        if not hasattr(state, 'texto_apoio') or state.texto_apoio is None:
            state.texto_apoio = ""
        if not hasattr(state, 'tipo_texto_apoio') or state.tipo_texto_apoio is None:
            state.tipo_texto_apoio = ""
        if not hasattr(state, 'perguntas') or state.perguntas is None:
            state.perguntas = []
        if not hasattr(state, 'padrao_resposta') or state.padrao_resposta is None:
            state.padrao_resposta = ""
        if not hasattr(state, 'quesitos_variaveis') or state.quesitos_variaveis is None:
            state.quesitos_variaveis = []
        if not hasattr(state, 'questao_final') or state.questao_final is None:
            state.questao_final = None
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            if flow_input:
                logger.info(f"  📚 Disciplina: {flow_input.disciplina}")
                logger.info(f"  📋 Tipo Questão: {flow_input.tipo_questao.value}")
                if flow_input.tipo_peca:
                    logger.info(f"  ⚖️ Tipo Peça: {flow_input.tipo_peca.value}")
            else:
                logger.info("  🔄 Usando dados já presentes no estado")
            
            logger.info("📤 SAÍDA PRODUZIDA:")
            logger.info(f"  📚 Disciplina: {state.disciplina}")
            logger.info(f"  📋 Tipo Questão: {state.tipo_questao.value}")
            if state.tipo_peca:
                logger.info(f"  ⚖️ Tipo Peça: {state.tipo_peca.value}")
            logger.info(f"  🆔 Execution ID: {state.execution_id}")
            logger.info(f"  ⏱️ Tempo Início: {state.tempo_inicio}")
            logger.info(f"  📊 Current Step: {state.current_step}")
            
            logger.info("🔍 DEBUG - VALORES FINAIS NO STATE:")
            logger.info(f"  🎯 disciplina: '{state.disciplina}'")
            logger.info(f"  🎯 tipo_questao: '{state.tipo_questao.value}' (tipo: {type(state.tipo_questao)})")
            if state.tipo_peca:
                logger.info(f"  🎯 tipo_peca: '{state.tipo_peca.value}' (tipo: {type(state.tipo_peca)})")
            
            logger.info("✅ Estado FlowState completamente inicializado")
            
    except Exception as e:
        logger.error(f"❌ Erro ao carregar inputs: {e}")
        raise 