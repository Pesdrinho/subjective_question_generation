"""
Flow Logger - Sistema de logging simplificado para flows.

Sistema de logging otimizado para tracking de execução de flows
usando apenas logs básicos.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

class FlowLogger:
    """
    Logger simplificado para flows conforme documentação CrewAI.
    """
    
    def __init__(self, name: str = "flow_logger"):
        """
        Inicializa o logger.
        
        Args:
            name: Nome do logger
        """
        self.logger = logging.getLogger(name)
        
        # Configurar apenas se não está configurado
        if not self.logger.handlers:
            self._setup_logger()
    
    def _setup_logger(self):
        """Configura o logger de forma simples."""
        # Configurar nível
        self.logger.setLevel(logging.INFO)
        
        # Configurar handler para console
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # Configurar formato
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s'
        )
        console_handler.setFormatter(formatter)
        
        # Adicionar handler
        self.logger.addHandler(console_handler)
    
    def info(self, message: str):
        """Log de informação."""
        self.logger.info(message)
    
    def error(self, message: str):
        """Log de erro."""
        self.logger.error(message)
    
    def warning(self, message: str):
        """Log de aviso."""
        self.logger.warning(message)
    
    def debug(self, message: str):
        """Log de debug."""
        self.logger.debug(message) 