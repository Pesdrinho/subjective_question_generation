"""
Módulo de helpers centralizados para crews.

Este módulo fornece utilitários compartilhados entre todas as crews
para eliminar duplicação de código e centralizar lógica comum.
"""

import os
import yaml
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)

class CrewConfigLoader:
    """
    Carregador centralizado de configurações YAML para crews.
    
    Fornece carregamento seguro e padronizado de configurações,
    com fallbacks apropriados para garantir robustez.
    """
    
    @staticmethod
    def load_config(config_path: str, config_type: str = "configuração") -> Dict[str, Any]:
        """
        Carrega configuração YAML de forma segura.
        
        Args:
            config_path: Caminho para o arquivo YAML
            config_type: Tipo de configuração (para logs)
            
        Returns:
            Dicionário com a configuração ou configuração vazia
        """
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as file:
                    config = yaml.safe_load(file)
                    if config is None:
                        logger.warning(f"Arquivo {config_type} vazio: {config_path}")
                        return {}
                    logger.info(f"{config_type.capitalize()} carregada com sucesso: {config_path}")
                    return config
            else:
                logger.warning(f"Arquivo de {config_type} não encontrado: {config_path}")
                return {}
        except yaml.YAMLError as e:
            logger.error(f"Erro de sintaxe YAML em {config_path}: {e}")
            return {}
        except Exception as e:
            logger.error(f"Erro ao carregar {config_type} de {config_path}: {e}")
            return {}
    
    @staticmethod
    def get_agent_config(agents_config: Dict[str, Any], agent_name: str) -> Dict[str, Any]:
        """
        Obtém configuração específica de um agente.
        
        Args:
            agents_config: Configuração completa dos agentes
            agent_name: Nome do agente desejado
            
        Returns:
            Configuração do agente ou configuração padrão
        """
        if agents_config and agent_name in agents_config:
            return agents_config[agent_name]
        
        # Configuração padrão de fallback
        return {
            'role': f'{agent_name.replace("_", " ").title()}',
            'goal': f'Executar tarefas relacionadas a {agent_name}',
            'backstory': f'Você é um especialista em {agent_name.replace("_", " ")}'
        }
    
    @staticmethod
    def get_task_config(tasks_config: Dict[str, Any], task_name: str) -> Dict[str, Any]:
        """
        Obtém configuração específica de uma tarefa.
        
        Args:
            tasks_config: Configuração completa das tarefas
            task_name: Nome da tarefa desejada
            
        Returns:
            Configuração da tarefa ou configuração padrão
        """
        if tasks_config and task_name in tasks_config:
            return tasks_config[task_name]
        
        # Configuração padrão de fallback
        return {
            'description': f'Executar {task_name.replace("_", " ")}',
            'expected_output': f'Resultado da execução de {task_name.replace("_", " ")}'
        }

class CrewValidationHelper:
    """
    Helper para validações comuns entre crews.
    
    Centraliza validações de entrada, saída e configuração
    para garantir consistência entre crews.
    """
    
    @staticmethod
    def validate_crew_inputs(inputs: Dict[str, Any], required_fields: List[str]) -> None:
        """
        Valida inputs obrigatórios para uma crew.
        
        Args:
            inputs: Dicionário de inputs
            required_fields: Lista de campos obrigatórios
            
        Raises:
            ValueError: Se campos obrigatórios estiverem ausentes
        """
        missing_fields = [field for field in required_fields if field not in inputs]
        if missing_fields:
            raise ValueError(f"Campos obrigatórios ausentes: {', '.join(missing_fields)}")
    
    @staticmethod
    def validate_agents_initialized(agents: List[Any]) -> None:
        """
        Valida se todos os agentes foram inicializados corretamente.
        
        Args:
            agents: Lista de agentes
            
        Raises:
            ValueError: Se algum agente não foi inicializado
        """
        if not agents:
            raise ValueError("Nenhum agente foi inicializado")
        
        if any(agent is None for agent in agents):
            raise ValueError("Um ou mais agentes não foram inicializados corretamente")
    
    @staticmethod
    def validate_tasks_configured(tasks: List[Any]) -> None:
        """
        Valida se todas as tarefas foram configuradas corretamente.
        
        Args:
            tasks: Lista de tarefas
            
        Raises:
            ValueError: Se alguma tarefa não foi configurada
        """
        if not tasks:
            raise ValueError("Nenhuma tarefa foi configurada")
        
        if any(task is None for task in tasks):
            raise ValueError("Uma ou mais tarefas não foram configuradas corretamente")
    
    @staticmethod
    def validate_tipo_questao_consistency(inputs: Dict[str, Any]) -> None:
        """
        Valida consistência entre tipo_questao e tipo_peca.
        
        Args:
            inputs: Dicionário de inputs
            
        Raises:
            ValueError: Se houver inconsistência
        """
        tipo_questao = inputs.get('tipo_questao', '').lower()
        tipo_peca = inputs.get('tipo_peca')
        
        if tipo_questao == 'peca' and not tipo_peca:
            raise ValueError("tipo_peca é obrigatório quando tipo_questao é 'peca'")
        
        if tipo_questao != 'peca' and tipo_peca:
            # Log de aviso mas não falha
            logger.warning(f"tipo_peca especificado mas tipo_questao é '{tipo_questao}', ignorando tipo_peca")

# Funções utilitárias adicionais
def normalize_tipo_questao(tipo: Optional[str]) -> str:
    """
    Normaliza tipo de questão para formato padrão.
    
    Args:
        tipo: Tipo de questão raw
        
    Returns:
        Tipo normalizado ('parecer', 'peca', ou 'padrao')
    """
    if not tipo:
        return 'padrao'
    
    tipo_lower = str(tipo).lower().strip()
    
    # Mapeamentos para normalização
    if tipo_lower in ['parecer', 'pareceres']:
        return 'parecer'
    elif tipo_lower in ['peca', 'peça', 'pecas', 'peças', 'processual']:
        return 'peca'
    elif tipo_lower in ['padrao', 'padrão', 'standard', 'normal', '']:
        return 'padrao'
    
    # Default para questões desconhecidas
    logger.warning(f"Tipo de questão desconhecido '{tipo}', defaulting para 'padrao'")
    return 'padrao'

def get_crew_input_safely(inputs: Dict[str, Any], key: str, default: Any = None) -> Any:
    """
    Obtém valor de input de forma segura.
    
    Args:
        inputs: Dicionário de inputs
        key: Chave desejada
        default: Valor padrão
        
    Returns:
        Valor encontrado ou padrão
    """
    try:
        return inputs.get(key, default)
    except (AttributeError, TypeError):
        logger.warning(f"Erro ao acessar input '{key}', usando valor padrão")
        return default 

def salvar_questao_em_arquivo(questao, disciplina: str) -> str:
    """
    Salva uma questão jurídica em arquivo JSON.
    
    Args:
        questao: Objeto QuestaoJuridica ou dict com a questão
        disciplina: Nome da disciplina para o arquivo
        
    Returns:
        str: Caminho do arquivo salvo
    """
    try:
        # Determinar diretório de saída
        current_dir = Path(__file__).parent.parent
        output_dir = current_dir / "outputs"
        output_dir.mkdir(exist_ok=True)
        
        # Gerar nome do arquivo
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        disciplina_safe = disciplina.replace(" ", "_").replace(",", "")
        filename = f"questao_{disciplina_safe}_{timestamp}.json"
        filepath = output_dir / filename
        
        # Converter questão para dict se necessário
        if hasattr(questao, 'model_dump'):
            questao_dict = questao.model_dump(mode='json')
        elif isinstance(questao, dict):
            questao_dict = questao
        else:
            questao_dict = {"questao": str(questao)}
        
        # Salvar arquivo
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(questao_dict, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"Questão salva em: {filepath}")
        return str(filepath)
        
    except Exception as e:
        logger.error(f"Erro ao salvar questão: {str(e)}")
        return f"erro_ao_salvar_{timestamp}.json" 