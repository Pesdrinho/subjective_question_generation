"""
State Tracker - Rastreador de Estado do Fluxo

Salva o estado completo após cada etapa do grafo para visualização detalhada
da evolução da questão jurídica sendo gerada.
"""

import contextvars
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from loguru import logger

from ..models.schemas import FlowState


class FlowStateTracker:
    """
    Rastreador que salva o estado completo após cada etapa do fluxo.
    
    Permite visualizar passo a passo como a questão jurídica está sendo construída,
    salvando todas as informações em arquivo para análise posterior.
    """
    
    def __init__(self, execution_id: str | None = None, output_dir: str = "flow_states"):
        """
        Inicializar o rastreador de estado.
        
        Args:
            execution_id: ID único da execução (gerado automaticamente se None)
            output_dir: Diretório onde salvar os arquivos de estado
        """
        self.execution_id = execution_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.state_history: List[Dict[str, Any]] = []
        self.current_step = 0
        self.start_time = time.time()
        
        # Arquivo principal de estado
        self.state_file = self.output_dir / f"flow_state_{self.execution_id}.json"
        self.readable_file = self.output_dir / f"flow_state_readable_{self.execution_id}.txt"
        
        # Inicializar arquivos
        self._initialize_files()
        
        logger.info(f"🎯 StateTracker inicializado - Execution ID: {self.execution_id}")
        logger.info(f"📁 Estados serão salvos em: {self.state_file}")
    
    def track_state_after_step(
        self, 
        step_name: str, 
        state: FlowState,
        step_description: str | None = None
    ) -> None:
        """
        Rastrear e salvar o estado após uma etapa.
        
        Args:
            step_name: Nome da etapa executada
            state: Estado atual do fluxo
            step_description: Descrição opcional da etapa
        """
        self.current_step += 1
        
        # Criar snapshot completo do estado
        state_snapshot = self._create_comprehensive_snapshot(
            step_name, state, step_description
        )
        
        # Adicionar ao histórico
        self.state_history.append(state_snapshot)
        
        # Salvar em arquivos
        self._save_state_to_files()
        
        # Log da operação
        logger.info(f"💾 Estado salvo após etapa {self.current_step}: {step_name}")
        self._log_state_summary(state_snapshot)
    
    def _create_comprehensive_snapshot(
        self, 
        step_name: str, 
        state: FlowState,
        step_description: str | None = None
    ) -> Dict[str, Any]:
        """Criar snapshot abrangente do estado."""
        current_time = datetime.now()
        
        # Extrair dados do estado
        if hasattr(state, 'model_dump'):
            state_data = state.model_dump()
        else:
            state_data = state.__dict__.copy()
        
        # Processar campos para melhor visualização
        processed_state = {}
        for key, value in state_data.items():
            if value is not None:
                if isinstance(value, str):
                    processed_state[key] = {
                        "type": "string",
                        "length": len(value),
                        "content": value,
                        "preview": value[:200] + "..." if len(value) > 200 else value
                    }
                elif isinstance(value, list):
                    processed_state[key] = {
                        "type": "list",
                        "length": len(value),
                        "content": value,
                        "preview": str(value)[:200] + "..." if len(str(value)) > 200 else str(value)
                    }
                elif isinstance(value, dict):
                    processed_state[key] = {
                        "type": "dict",
                        "keys": list(value.keys()),
                        "length": len(value),
                        "content": value,
                        "preview": str(value)[:200] + "..." if len(str(value)) > 200 else str(value)
                    }
                else:
                    processed_state[key] = {
                        "type": type(value).__name__,
                        "content": value,
                        "preview": str(value)
                    }
            else:
                processed_state[key] = {
                    "type": "None",
                    "content": None,
                    "preview": "None"
                }
        
        return {
            "step_number": self.current_step,
            "step_name": step_name,
            "step_description": step_description or f"Execução da etapa {step_name}",
            "timestamp": current_time.isoformat(),
            "elapsed_time": time.time() - self.start_time,
            "state_data": processed_state,
            "questao_progress": self._analyze_questao_progress(state_data),
            "metadata": {
                "execution_id": self.execution_id,
                "total_fields": len(processed_state),
                "filled_fields": sum(1 for v in processed_state.values() if v["content"] is not None),
                "completion_percentage": self._calculate_completion_percentage(processed_state)
            }
        }
    
    def _analyze_questao_progress(self, state_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analisar o progresso da criação da questão jurídica."""
        progress = {
            "basic_info": {
                "disciplina": state_data.get("disciplina") is not None,
                "tipo_questao": state_data.get("tipo_questao") is not None,
                "tipo_peca": state_data.get("tipo_peca") is not None
            },
            "configuration": {
                "prompts": state_data.get("prompts") is not None and bool(state_data.get("prompts")),
                "quesitos_fixos": state_data.get("quesitos_fixos_config") is not None and bool(state_data.get("quesitos_fixos_config"))
            },
            "content_generation": {
                "texto_apoio": state_data.get("texto_apoio") is not None and bool(state_data.get("texto_apoio", "").strip()),
                "perguntas": state_data.get("perguntas") is not None and bool(state_data.get("perguntas")),
                "padrao_resposta": state_data.get("padrao_resposta") is not None and bool(state_data.get("padrao_resposta", "").strip()),
                "quesitos_variaveis": state_data.get("quesitos_variaveis") is not None and bool(state_data.get("quesitos_variaveis"))
            },
            "final_output": {
                "questao_final": state_data.get("questao_final") is not None
            }
        }
        
        # Calcular percentuais de conclusão por categoria
        categories = list(progress.keys())  # Criar lista estática das chaves
        for category in categories:
            items = progress[category]
            completed = sum(1 for completed in items.values() if completed)
            total = len(items)
            progress[f"{category}_completion"] = f"{completed}/{total} ({completed/total*100:.0f}%)"
        
        return progress
    
    def _calculate_completion_percentage(self, processed_state: Dict[str, Any]) -> float:
        """Calcular percentual de conclusão geral."""
        important_fields = [
            "disciplina", "tipo_questao", "prompts", "quesitos_fixos_config",
            "texto_apoio", "perguntas", "padrao_resposta", "quesitos_variaveis", "questao_final"
        ]
        
        completed_important = sum(
            1 for field in important_fields 
            if field in processed_state and processed_state[field]["content"] is not None
        )
        
        return (completed_important / len(important_fields)) * 100
    
    def _save_state_to_files(self) -> None:
        """Salvar estado em arquivos JSON e texto legível."""
        # Salvar JSON completo
        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump({
                "execution_metadata": {
                    "execution_id": self.execution_id,
                    "start_time": self.start_time,
                    "current_time": time.time(),
                    "total_steps": self.current_step
                },
                "state_history": self.state_history
            }, f, ensure_ascii=False, indent=2, default=str)
        
        # Salvar arquivo legível
        self._save_readable_state()
    
    def _save_readable_state(self) -> None:
        """Salvar arquivo de estado em formato legível."""
        with open(self.readable_file, 'w', encoding='utf-8') as f:
            f.write("=" * 100 + "\n")
            f.write(f"RASTREAMENTO DE ESTADO DO FLUXO - ID: {self.execution_id}\n")
            f.write(f"Gerado em: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 100 + "\n\n")
            
            for i, snapshot in enumerate(self.state_history, 1):
                f.write(f"{'🎯' * 20} ETAPA {i}: {snapshot['step_name'].upper()} {'🎯' * 20}\n")
                f.write(f"Descrição: {snapshot['step_description']}\n")
                f.write(f"Timestamp: {snapshot['timestamp']}\n")
                f.write(f"Tempo decorrido: {snapshot['elapsed_time']:.2f}s\n")
                f.write(f"Progresso geral: {snapshot['metadata']['completion_percentage']:.1f}%\n\n")
                
                # Progresso da questão
                f.write("📊 PROGRESSO DA QUESTÃO:\n")
                progress = snapshot['questao_progress']
                f.write(f"  🔹 Informações básicas: {progress['basic_info_completion']}\n")
                f.write(f"  🔹 Configuração: {progress['configuration_completion']}\n")
                f.write(f"  🔹 Geração de conteúdo: {progress['content_generation_completion']}\n")
                f.write(f"  🔹 Resultado final: {progress['final_output_completion']}\n\n")
                
                # Estado detalhado
                f.write("📋 ESTADO DETALHADO:\n")
                for field_name, field_data in snapshot['state_data'].items():
                    if field_data['content'] is not None:
                        f.write(f"  ✅ {field_name} ({field_data['type']}):\n")
                        
                        if field_data['type'] == 'string':
                            f.write(f"     📏 Comprimento: {field_data['length']} caracteres\n")
                            f.write(f"     👀 Preview: {field_data['preview']}\n")
                        elif field_data['type'] in ['list', 'dict']:
                            f.write(f"     📏 Comprimento: {field_data['length']} items\n")
                            f.write(f"     👀 Preview: {field_data['preview']}\n")
                        else:
                            f.write(f"     💭 Valor: {field_data['preview']}\n")
                    else:
                        f.write(f"  ❌ {field_name}: None\n")
                
                f.write("\n" + "-" * 100 + "\n\n")
    
    def _log_state_summary(self, snapshot: Dict[str, Any]) -> None:
        """Log resumido do estado atual."""
        metadata = snapshot['metadata']
        progress = snapshot['questao_progress']
        
        logger.info(f"📊 Progresso geral: {metadata['completion_percentage']:.1f}%")
        logger.info(f"📈 Campos preenchidos: {metadata['filled_fields']}/{metadata['total_fields']}")
        
        # Status por categoria
        categories = {
            "basic_info": "Informações Básicas",
            "configuration": "Configuração",
            "content_generation": "Geração de Conteúdo",
            "final_output": "Resultado Final"
        }
        
        for key, name in categories.items():
            completion = progress.get(f"{key}_completion", "0/0 (0%)")
            logger.info(f"  🔹 {name}: {completion}")
    
    def _initialize_files(self) -> None:
        """Inicializar arquivos de estado."""
        # Criar arquivo JSON vazio
        initial_data = {
            "execution_metadata": {
                "execution_id": self.execution_id,
                "start_time": self.start_time,
                "created_at": datetime.now().isoformat()
            },
            "state_history": []
        }
        
        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump(initial_data, f, ensure_ascii=False, indent=2)
        
        # Criar arquivo legível inicial
        with open(self.readable_file, 'w', encoding='utf-8') as f:
            f.write(f"RASTREAMENTO DE ESTADO - Execution ID: {self.execution_id}\n")
            f.write(f"Criado em: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("Estado será atualizado após cada etapa do fluxo...\n\n")
    
    def get_current_summary(self) -> Dict[str, Any]:
        """Obter resumo atual do estado."""
        if not self.state_history:
            return {"status": "No state tracked yet"}
        
        latest = self.state_history[-1]
        return {
            "execution_id": self.execution_id,
            "current_step": self.current_step,
            "latest_step": latest['step_name'],
            "completion_percentage": latest['metadata']['completion_percentage'],
            "elapsed_time": latest['elapsed_time'],
            "files": {
                "json": str(self.state_file),
                "readable": str(self.readable_file)
            }
        }


# Instância global para uso fácil
# Rastreador da execução corrente.
#
# `ContextVar`, e não global de módulo: desde que o grafo passou a `ainvoke`,
# duas gerações podem estar em voo no mesmo processo (a API já expõe
# `/gerar-questao-async`). Com um global, elas gravariam o rastro uma da outra
# no mesmo arquivo, e o registro de estado deixaria de servir para auditar
# qualquer uma das duas.
#
# A variável sobrevive ao salto para nó síncrono do LangGraph, porque o
# despacho ao executor passa por `copy_context().run`.
_tracker_atual: contextvars.ContextVar[Optional[FlowStateTracker]] = contextvars.ContextVar(
    "flow_state_tracker", default=None
)


def initialize_state_tracking(execution_id: str | None = None) -> FlowStateTracker:
    """
    Inicializar rastreamento global de estado.
    
    Args:
        execution_id: ID único da execução
        
    Returns:
        Instância do FlowStateTracker
    """
    tracker = FlowStateTracker(execution_id)
    _tracker_atual.set(tracker)
    return tracker


def track_state(step_name: str, state: FlowState, description: str | None = None) -> None:
    """
    Rastrear estado usando o tracker global.
    
    Args:
        step_name: Nome da etapa
        state: Estado atual
        description: Descrição opcional
    """
    tracker = _tracker_atual.get()
    if tracker is None:
        logger.warning("⚠️ StateTracker não foi inicializado. Chamando initialize_state_tracking()...")
        tracker = initialize_state_tracking()

    tracker.track_state_after_step(step_name, state, description)


def tracker_atual() -> Optional[FlowStateTracker]:
    """
    O rastreador da execução corrente, ou `None`.

    Existe para tornar o `ContextVar` inspecionável: `get_tracking_summary()`
    só devolve o `execution_id` depois que alguma etapa foi registrada, e o
    isolamento entre execuções concorrentes precisa ser verificável antes
    disso.
    """
    return _tracker_atual.get()


def get_tracking_summary() -> Dict[str, Any]:
    """Obter resumo do rastreamento atual."""
    tracker = _tracker_atual.get()
    if tracker is None:
        return {"status": "No tracking initialized"}

    return tracker.get_current_summary() 