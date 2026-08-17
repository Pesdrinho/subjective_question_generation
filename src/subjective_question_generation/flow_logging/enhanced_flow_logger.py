"""
Enhanced Flow Logger - Sistema de logging aprimorado para debugging do fluxo.

Fornece logs detalhados e estruturados para facilitar o debugging e monitoramento
do fluxo de dados entre as etapas do LangGraph.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from loguru import logger

from ..models.schemas import FlowState


class EnhancedFlowLogger:
    """
    Logger aprimorado para debugging detalhado do fluxo.
    
    Fornece funcionalidades avançadas de logging incluindo:
    - Logs estruturados por etapa
    - Comparação de estados entre etapas
    - Detecção de dados perdidos
    - Dump de estado completo para debug
    """
    
    def __init__(self, debug_mode: bool = False):
        """
        Inicializar logger aprimorado.
        
        Args:
            debug_mode: Se deve usar modo debug com logs mais verbosos
        """
        self.debug_mode = debug_mode
        self.execution_states: List[Dict[str, Any]] = []
        self.step_history: List[str] = []
        
    def log_step_start(self, step_name: str, state: FlowState) -> None:
        """
        Log do início de uma etapa do fluxo.
        
        Args:
            step_name: Nome da etapa
            state: Estado atual do fluxo
        """
        logger.info(f"🚀 INICIANDO ETAPA: {step_name.upper()}")
        
        # Salvar snapshot do estado
        state_snapshot = self._create_state_snapshot(state, step_name, "start")
        self.execution_states.append(state_snapshot)
        self.step_history.append(step_name)
        
        # Log básico sempre
        logger.info(f"  📚 Disciplina: {state.disciplina}")
        logger.info(f"  📋 Tipo: {state.tipo_questao.value if hasattr(state.tipo_questao, 'value') else state.tipo_questao}")
        if state.tipo_peca:
            logger.info(f"  ⚖️ Peça: {state.tipo_peca.value if hasattr(state.tipo_peca, 'value') else state.tipo_peca}")
        
        # Verificar campos esperados para a etapa
        self._validate_step_requirements(step_name, state, "entrada")
        
        # Log detalhado se debug mode
        if self.debug_mode:
            self._log_full_state(state, f"INÍCIO {step_name}")
    
    def log_step_end(
        self, 
        step_name: str, 
        state: FlowState,
        modified_fields: List[str] | None = None
    ) -> None:
        """
        Log do fim de uma etapa do fluxo.
        
        Args:
            step_name: Nome da etapa
            state: Estado após execução
            modified_fields: Lista de campos que foram modificados
        """
        logger.info(f"✅ FINALIZANDO ETAPA: {step_name.upper()}")
        
        # Salvar snapshot do estado final
        state_snapshot = self._create_state_snapshot(state, step_name, "end")
        self.execution_states.append(state_snapshot)
        
        # Verificar campos esperados de saída
        self._validate_step_requirements(step_name, state, "saida")
        
        # Log dos campos modificados
        if modified_fields:
            logger.info("🔄 CAMPOS MODIFICADOS:")
            for field in modified_fields:
                value = getattr(state, field, None)
                self._log_field_change(field, value)
        
        # Comparar com estado anterior
        if len(self.execution_states) >= 2:
            self._compare_states(
                self.execution_states[-2], 
                self.execution_states[-1],
                step_name
            )
        
        logger.info(f"⏱️ Etapa {step_name} concluída")
        logger.info("─" * 50)  # Separador visual
    
    def log_validation_error(self, step_name: str, missing_fields: List[str]) -> None:
        """
        Log de erros de validação.
        
        Args:
            step_name: Nome da etapa
            missing_fields: Campos ausentes
        """
        logger.error(f"❌ ERRO DE VALIDAÇÃO NA ETAPA {step_name.upper()}:")
        for field in missing_fields:
            logger.error(f"  ❌ Campo ausente: {field}")
        
        # Sugerir possível causa
        if len(self.step_history) > 0:
            last_step = self.step_history[-1]
            logger.error(f"  💡 Possível causa: Etapa '{last_step}' não forneceu esses campos")
    
    def save_execution_debug(self, execution_id: str | None = None) -> str:
        """
        Salvar log de debug completo da execução.
        
        Args:
            execution_id: ID único da execução
            
        Returns:
            Caminho do arquivo salvo
        """
        if not execution_id:
            execution_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        debug_data = {
            "execution_id": execution_id,
            "timestamp": datetime.now().isoformat(),
            "step_history": self.step_history,
            "total_steps": len(self.step_history),
            "state_snapshots": self.execution_states,
            "summary": self._generate_execution_summary()
        }
        
        # Criar diretório de debug se não existir
        debug_dir = Path("debug_logs")
        debug_dir.mkdir(exist_ok=True)
        
        # Salvar arquivo
        debug_file = debug_dir / f"flow_debug_{execution_id}.json"
        with open(debug_file, 'w', encoding='utf-8') as f:
            json.dump(debug_data, f, ensure_ascii=False, indent=2, default=str)
        
        logger.info(f"💾 Debug completo salvo em: {debug_file}")
        return str(debug_file)
    
    def _create_state_snapshot(
        self, 
        state: FlowState, 
        step_name: str,
        phase: str
    ) -> Dict[str, Any]:
        """Criar snapshot do estado atual."""
        snapshot = {
            "step": step_name,
            "phase": phase,  # "start" ou "end"
            "timestamp": datetime.now().isoformat(),
            "state": {}
        }
        
        # Extrair dados do estado
        if hasattr(state, 'model_dump'):
            state_data = state.model_dump()
        else:
            state_data = state.__dict__.copy()
        
        # Processar cada campo
        for key, value in state_data.items():
            if value is not None:
                if isinstance(value, str):
                    snapshot["state"][key] = {
                        "type": "string",
                        "length": len(value),
                        "preview": value[:100] + "..." if len(value) > 100 else value
                    }
                elif isinstance(value, (list, dict)):
                    snapshot["state"][key] = {
                        "type": type(value).__name__,
                        "length": len(value),
                        "preview": str(value)[:100] + "..." if len(str(value)) > 100 else str(value)
                    }
                else:
                    snapshot["state"][key] = {
                        "type": type(value).__name__,
                        "value": str(value)
                    }
            else:
                snapshot["state"][key] = {
                    "type": "None",
                    "value": None
                }
        
        return snapshot
    
    def _validate_step_requirements(
        self, 
        step_name: str, 
        state: FlowState,
        requirement_type: str
    ) -> None:
        """Validar se os campos necessários estão presentes."""
        from ..utils.state_helpers import get_step_requirements
        
        requirements = get_step_requirements()
        if step_name not in requirements:
            return
        
        required_fields = requirements[step_name][requirement_type]
        missing_fields = []
        
        for field in required_fields:
            value = getattr(state, field, None)
            if value is None or (isinstance(value, str) and not value.strip()):
                missing_fields.append(field)
        
        if missing_fields:
            if requirement_type == "entrada":
                logger.warning(f"⚠️ CAMPOS DE ENTRADA AUSENTES EM {step_name.upper()}: {missing_fields}")
            else:
                logger.warning(f"⚠️ CAMPOS DE SAÍDA NÃO PRODUZIDOS EM {step_name.upper()}: {missing_fields}")
    
    def _log_field_change(self, field_name: str, value: Any) -> None:
        """Log detalhado de mudança em um campo."""
        if value is None:
            logger.info(f"  ❌ {field_name}: None")
        elif isinstance(value, str):
            preview = value[:100] + "..." if len(value) > 100 else value
            logger.info(f"  ✅ {field_name}: {len(value)} chars")
            if self.debug_mode:
                logger.debug(f"    Preview: {preview}")
        elif isinstance(value, (list, dict)):
            logger.info(f"  ✅ {field_name}: {type(value).__name__} com {len(value)} items")
            if self.debug_mode:
                logger.debug(f"    Conteúdo: {value}")
        else:
            logger.info(f"  ✅ {field_name}: {type(value).__name__} = {value}")
    
    def _compare_states(
        self, 
        before: Dict[str, Any], 
        after: Dict[str, Any],
        step_name: str
    ) -> None:
        """Comparar estados antes e depois de uma etapa."""
        if not self.debug_mode:
            return
        
        logger.debug(f"🔍 COMPARAÇÃO DE ESTADOS - {step_name.upper()}:")
        
        before_fields = set(before["state"].keys())
        after_fields = set(after["state"].keys())
        
        # Campos adicionados
        added_fields = after_fields - before_fields
        if added_fields:
            logger.debug(f"  🆕 Campos adicionados: {added_fields}")
        
        # Campos removidos (não deveria acontecer)
        removed_fields = before_fields - after_fields
        if removed_fields:
            logger.warning(f"  ❌ Campos removidos: {removed_fields}")
        
        # Campos modificados
        for field in before_fields.intersection(after_fields):
            if before["state"][field] != after["state"][field]:
                logger.debug(f"  🔄 {field}: MODIFICADO")
    
    def _log_full_state(self, state: FlowState, context: str) -> None:
        """Log completo do estado (apenas em debug mode)."""
        if not self.debug_mode:
            return
        
        logger.debug(f"🔍 ESTADO COMPLETO - {context}:")
        
        if hasattr(state, 'model_dump'):
            state_data = state.model_dump()
        else:
            state_data = state.__dict__.copy()
        
        for key, value in state_data.items():
            if value is not None:
                if isinstance(value, str):
                    logger.debug(f"  {key}: str({len(value)} chars)")
                elif isinstance(value, (list, dict)):
                    logger.debug(f"  {key}: {type(value).__name__}({len(value)} items)")
                else:
                    logger.debug(f"  {key}: {type(value).__name__} = {value}")
            else:
                logger.debug(f"  {key}: None")
    
    def _generate_execution_summary(self) -> Dict[str, Any]:
        """Gerar resumo da execução."""
        return {
            "total_steps": len(self.step_history),
            "steps_executed": self.step_history,
            "total_state_snapshots": len(self.execution_states),
            "execution_duration": "calculated_at_runtime",
            "successful_completion": len(self.step_history) > 0
        }