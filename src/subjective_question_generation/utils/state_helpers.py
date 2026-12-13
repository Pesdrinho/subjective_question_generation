"""
Utilitários para auxiliar na gestão de estado do fluxo LangGraph.

Funções para propagação automática de dados e logging estruturado entre etapas.
"""

from typing import Any, Dict, List

from loguru import logger

from ..models.schemas import FlowState


def log_state_transition(
    step_name: str, 
    state: FlowState, 
    modified_fields: List[str] | None = None,
    show_full_state: bool = False
) -> None:
    """
    Log estruturado da transição de estado entre etapas.
    
    Args:
        step_name: Nome da etapa atual
        state: Estado atual do fluxo
        modified_fields: Lista de campos que foram modificados nesta etapa
        show_full_state: Se deve mostrar o estado completo (para debug)
    """
    logger.info(f"🔄 ETAPA: {step_name}")
    
    # Log dos dados básicos sempre presentes
    logger.info("📊 ESTADO ATUAL:")
    logger.info(f"  📚 Disciplina: {state.disciplina}")
    logger.info(f"  📋 Tipo: {state.tipo_questao.value if hasattr(state.tipo_questao, 'value') else state.tipo_questao}")
    if state.tipo_peca:
        logger.info(f"  ⚖️ Peça: {state.tipo_peca.value if hasattr(state.tipo_peca, 'value') else state.tipo_peca}")
    logger.info(f"  🆔 Execution ID: {getattr(state, 'execution_id', 'N/A')}")
    logger.info(f"  📊 Current Step: {getattr(state, 'current_step', 'N/A')}")
    
    # Log dos campos que foram modificados nesta etapa
    if modified_fields:
        logger.info("🔄 CAMPOS MODIFICADOS NESTA ETAPA:")
        for field in modified_fields:
            value = getattr(state, field, None)
            if value is not None:
                if isinstance(value, str):
                    preview = value[:100] + "..." if len(value) > 100 else value
                    logger.info(f"  ✅ {field}: {len(value)} chars - {preview}")
                elif isinstance(value, (list, dict)):
                    logger.info(f"  ✅ {field}: {len(value)} items")
                else:
                    logger.info(f"  ✅ {field}: {type(value).__name__}")
            else:
                logger.info(f"  ❌ {field}: None")
    
    # Log do estado completo se solicitado (para debug)
    if show_full_state:
        logger.debug("🔍 ESTADO COMPLETO (DEBUG):")
        state_dict = state.model_dump() if hasattr(state, 'model_dump') else state.__dict__
        for key, value in state_dict.items():
            if value is not None:
                if isinstance(value, str) and len(value) > 50:
                    logger.debug(f"  {key}: {type(value).__name__} ({len(value)} chars)")
                elif isinstance(value, (list, dict)):
                    logger.debug(f"  {key}: {type(value).__name__} ({len(value)} items)")
                else:
                    logger.debug(f"  {key}: {value}")


def validate_required_fields(
    state: FlowState, 
    required_fields: List[str], 
    step_name: str
) -> bool:
    """
    Valida se os campos obrigatórios estão presentes no estado.
    
    Args:
        state: Estado atual do fluxo
        required_fields: Lista de campos obrigatórios
        step_name: Nome da etapa (para logging)
        
    Returns:
        True se todos os campos estão presentes, False caso contrário
    """
    missing_fields = []
    
    for field in required_fields:
        value = getattr(state, field, None)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing_fields.append(field)
    
    if missing_fields:
        logger.error(f"❌ ETAPA {step_name}: Campos obrigatórios ausentes: {missing_fields}")
        return False
    
    logger.info(f"✅ ETAPA {step_name}: Todos os campos obrigatórios presentes")
    return True


def create_state_update(
    state: FlowState,
    updates: Dict[str, Any],
    step_name: str
) -> Dict[str, Any]:
    """
    Cria um dicionário com as atualizações do estado, preservando todos os campos existentes.
    
    Args:
        state: Estado atual do fluxo
        updates: Dicionário com as atualizações a serem aplicadas
        step_name: Nome da etapa atual
        
    Returns:
        Dicionário completo para retornar do nó LangGraph
    """
    # Extrair todos os campos do estado atual
    if hasattr(state, 'model_dump'):
        current_state = state.model_dump()
    else:
        current_state = state.__dict__.copy()
    
    # Aplicar as atualizações
    current_state.update(updates)
    
    # Sempre atualizar o current_step
    current_state['current_step'] = step_name
    
    # Log das mudanças
    if updates:
        logger.info(f"📤 SAÍDA DA ETAPA {step_name}:")
        for key, value in updates.items():
            if isinstance(value, str):
                preview = value[:100] + "..." if len(value) > 100 else value
                logger.info(f"  🆕 {key}: {len(value)} chars")
                logger.debug(f"    Preview: {preview}")
            elif isinstance(value, (list, dict)):
                logger.info(f"  🆕 {key}: {len(value)} items")
            else:
                logger.info(f"  🆕 {key}: {type(value).__name__}")
    
    return current_state


def get_step_requirements() -> Dict[str, Dict[str, List[str]]]:
    """
    Retorna os requisitos de cada etapa do fluxo.
    
    Returns:
        Dicionário com requisitos de entrada e saída de cada etapa
    """
    return {
        "carregar_inputs": {
            "entrada": ["disciplina", "tipo_questao"],
            "saida": ["execution_id", "tempo_inicio", "current_step"]
        },
        "selecionar_prompts": {
            "entrada": ["disciplina", "tipo_questao"],
            "saida": ["prompts", "quesitos_fixos_config"]
        },
        "realizar_pesquisa": {
            "entrada": ["disciplina", "prompts"],
            "saida": [
                "contexto_pesquisa",
                "fontes_pesquisa",
                "referencias_rag",
                "fontes_com_falha",
            ]
        },
        "preparar_contexto_geracao": {
            "entrada": ["disciplina", "tipo_questao"],
            "saida": [
                "material_pesquisado",
                "generation_context_id",
                "generation_context_hash",
                "context_ready",
                "resumo_evidencia",
                "fontes_com_falha",
            ]
        },
        "gerar_texto_apoio": {
            "entrada": ["disciplina", "prompts", "contexto_pesquisa"],
            "saida": ["texto_apoio", "tipo_texto_apoio"]
        },
        "gerar_perguntas": {
            "entrada": ["disciplina", "prompts", "texto_apoio"],
            "saida": ["perguntas"]
        },
        "gerar_resposta": {
            "entrada": ["disciplina", "prompts", "texto_apoio", "perguntas"],
            "saida": ["padrao_resposta"]
        },
        "verificar_legislacao_citada": {
            "entrada": ["texto_apoio", "perguntas", "padrao_resposta"],
            "saida": ["legislacao_consultada", "contexto_legislacao", "fontes_com_falha"]
        },
        "gerar_explicacao_espelho": {
            "entrada": ["disciplina", "tipo_questao", "texto_apoio", "perguntas", "padrao_resposta"],
            "saida": ["explicacao_espelho"]
        },
        "gerar_quesitos": {
            "entrada": ["disciplina", "prompts", "quesitos_fixos_config"],
            "saida": ["quesitos_variaveis"]
        },
        "avaliar_gates": {
            "entrada": ["texto_apoio", "perguntas", "padrao_resposta"],
            "saida": ["auditoria_validacao"]
        },
        "formatar_questao": {
            "entrada": [
                "disciplina", "tipo_questao", "texto_apoio", "perguntas", 
                "padrao_resposta", "quesitos_variaveis", "quesitos_fixos_config",
                "referencias_rag", "legislacao_consultada"
            ],
            "saida": ["questao_final"]
        }
    } 