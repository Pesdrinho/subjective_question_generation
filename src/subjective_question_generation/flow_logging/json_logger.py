"""
Logger JSON estruturado para LangGraph workflows.
Salva logs tanto no terminal quanto em arquivos com data.
"""

import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass
class LogEntry:
    """Estrutura padronizada de entrada de log."""
    timestamp: str
    level: str
    component: str
    function: str
    message: str
    data: Optional[Dict[str, Any]] = None
    execution_id: Optional[str] = None
    step_id: Optional[str] = None

class JSONFlowLogger:
    """Logger JSON estruturado para fluxos LangGraph."""
    
    def __init__(self, component_name: str = "langgraph_flow"):
        self.component = component_name
        self.execution_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        self.log_file = self._setup_log_file()
        self.console_logger = self._setup_console_logger()
        self.step_counter = 0
        
        # Log inicial
        self.log_step("logger_init", f"JSONFlowLogger inicializado para {component_name}")
    
    def _setup_log_file(self) -> Path:
        """Cria arquivo de log com timestamp no nome."""
        log_dir = Path("debug_logs")
        log_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = log_dir / f"langgraph_execution_{timestamp}.json"
        
        # Criar arquivo inicial
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump({
                "execution_start": datetime.now().isoformat(),
                "component": self.component,
                "execution_id": self.execution_id,
                "entries": []
            }, f, indent=2, ensure_ascii=False)
        
        return log_file
    
    def _setup_console_logger(self) -> logging.Logger:
        """Configura logger para console."""
        logger = logging.getLogger(f"{self.component}_{self.execution_id}")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def log_step(self, step: str, message: str, data: Optional[Dict[str, Any]] = None, level: str = "INFO"):
        """
        Registra um passo do fluxo.
        
        Args:
            step: Nome/ID do passo
            message: Mensagem descritiva
            data: Dados adicionais (serão convertidos para JSON)
            level: Nível do log (INFO, ERROR, WARNING, DEBUG)
        """
        self.step_counter += 1
        
        # Criar entrada de log
        entry = LogEntry(
            timestamp=datetime.now().isoformat(),
            level=level,
            component=self.component,
            function=step,
            message=message,
            data=data,
            execution_id=self.execution_id,
            step_id=f"{step}_{self.step_counter}"
        )
        
        # Log no console
        console_msg = f"[{step}] {message}"
        if data:
            console_msg += f" | Data: {json.dumps(data, default=str, ensure_ascii=False)[:200]}..."
        
        getattr(self.console_logger, level.lower())(console_msg)
        
        # Salvar no arquivo JSON
        self._append_to_file(entry)
    
    def _append_to_file(self, entry: LogEntry):
        """Adiciona entrada ao arquivo JSON."""
        try:
            # Ler arquivo existente
            with open(self.log_file, 'r', encoding='utf-8') as f:
                log_data = json.load(f)
            
            # Adicionar nova entrada
            log_data["entries"].append(asdict(entry))
            log_data["last_updated"] = datetime.now().isoformat()
            log_data["total_steps"] = len(log_data["entries"])
            
            # Escrever de volta
            with open(self.log_file, 'w', encoding='utf-8') as f:
                json.dump(log_data, f, indent=2, ensure_ascii=False, default=str)
                
        except Exception as e:
            self.console_logger.error(f"Erro ao salvar log: {e}")
    
    def info(self, message: str, data: Optional[Dict[str, Any]] = None):
        """Log de informação."""
        self.log_step("info", message, data, "INFO")
    
    def error(self, message: str, data: Optional[Dict[str, Any]] = None):
        """Log de erro."""
        self.log_step("error", message, data, "ERROR")
    
    def warning(self, message: str, data: Optional[Dict[str, Any]] = None):
        """Log de warning."""
        self.log_step("warning", message, data, "WARNING")
    
    def debug(self, message: str, data: Optional[Dict[str, Any]] = None):
        """Log de debug."""
        self.log_step("debug", message, data, "DEBUG")
    
    def get_legacy_logger(self):
        """
        Retorna logger legacy para compatibilidade.
        
        Permite usar json_logger.get_legacy_logger() onde antes
        era usado FlowLogger diretamente.
        """
        from .flow_logger import FlowLogger
        return FlowLogger(self.component) 