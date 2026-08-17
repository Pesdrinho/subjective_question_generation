"""
Gerenciador centralizado de logs para o sistema.
"""

from typing import ClassVar, Dict

from .flow_logger import FlowLogger
from .json_logger import JSONFlowLogger


class LogManager:
    """Gerenciador centralizado de logging."""

    # Registro compartilhado por processo, deliberadamente: é o que faz
    # get_logger devolver a mesma instância para o mesmo componente.
    _instances: ClassVar[Dict[str, JSONFlowLogger]] = {}
    
    @classmethod
    def get_logger(cls, component_name: str) -> JSONFlowLogger:
        """
        Obtém ou cria logger para componente específico.
        
        Args:
            component_name: Nome do componente
            
        Returns:
            JSONFlowLogger configurado
        """
        if component_name not in cls._instances:
            cls._instances[component_name] = JSONFlowLogger(component_name)
        return cls._instances[component_name]
    
    @classmethod
    def get_legacy_logger(cls, component_name: str = "flow_logger") -> FlowLogger:
        """
        Obtém logger legado para compatibilidade.
        
        Args:
            component_name: Nome do componente
            
        Returns:
            FlowLogger legado
        """
        return FlowLogger(component_name) 