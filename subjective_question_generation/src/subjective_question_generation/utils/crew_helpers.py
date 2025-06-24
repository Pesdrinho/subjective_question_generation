"""
Módulo de helpers centralizados para crews.

Este módulo centraliza funções comuns utilizadas por múltiplas crews,
eliminando duplicação de código e garantindo consistência.
"""

import os
import yaml
from typing import Dict, Any, Optional
from crewai.tasks.task_output import TaskOutput
from ..models.base import TipoQuestao, TipoPeca

class CrewConditionChecker:
    """
    Classe para verificação de condições de execução de tasks condicionais.
    
    Centraliza a lógica de detecção de tipos de questão para uso
    em conditional tasks de diferentes crews.
    """
    
    def __init__(self, crew_inputs: Optional[Dict[str, Any]] = None):
        """
        Inicializa o verificador de condições.
        
        Args:
            crew_inputs: Inputs do crew para verificação
        """
        self.crew_inputs = crew_inputs or {}
    
    def is_parecer(self, output: Optional[TaskOutput] = None) -> bool:
        """
        Verifica se o tipo de questão é PARECER.
        
        Args:
            output: Output da task anterior (opcional)
            
        Returns:
            True se for tipo PARECER
        """
        return self._check_questao_type('parecer', output)
    
    def is_peca(self, output: Optional[TaskOutput] = None) -> bool:
        """
        Verifica se o tipo de questão é PEÇA.
        
        Args:
            output: Output da task anterior (opcional)
            
        Returns:
            True se for tipo PEÇA
        """
        return self._check_questao_type('peca', output)
    
    def is_padrao(self, output: Optional[TaskOutput] = None) -> bool:
        """
        Verifica se o tipo de questão é PADRÃO.
        
        Args:
            output: Output da task anterior (opcional)
            
        Returns:
            True se for tipo PADRÃO (default)
        """
        return self._check_questao_type('padrao', output)
    
    def _check_questao_type(self, expected_type: str, output: Optional[TaskOutput] = None) -> bool:
        """
        Verifica se o tipo de questão corresponde ao esperado.
        
        Args:
            expected_type: Tipo esperado ('parecer', 'peca', 'padrao')
            output: Output da task anterior (opcional)
            
        Returns:
            True se o tipo corresponder
        """
        try:
            # Estratégia 1: Verificar através dos inputs do crew
            if 'tipo_questao' in self.crew_inputs:
                crew_type = str(self.crew_inputs['tipo_questao']).lower()
                if expected_type == 'padrao':
                    return crew_type in ['padrao', ''] or crew_type not in ['parecer', 'peca']
                return crew_type == expected_type
            
            # Estratégia 2: Verificar através do output da task anterior
            if output and hasattr(output, 'raw') and isinstance(output.raw, dict):
                # Verificar diretamente nos dados
                if 'tipo_questao' in output.raw:
                    output_type = str(output.raw['tipo_questao']).lower()
                    if expected_type == 'padrao':
                        return output_type in ['padrao', '']
                    return output_type == expected_type
                
                # Verificar dentro de question_data
                question_data = output.raw.get('question_data', {})
                if 'tipo_questao' in question_data:
                    question_type = str(question_data['tipo_questao']).lower()
                    if expected_type == 'padrao':
                        return question_type in ['padrao', '']
                    return question_type == expected_type
            
            # Estratégia 3: Default para PADRAO se não conseguir determinar
            return expected_type == 'padrao'
            
        except Exception as e:
            # Log do erro (se logger estiver disponível)
            print(f"Erro ao verificar tipo de questão: {e}")
            return expected_type == 'padrao'  # Default para PADRAO em caso de erro

class CrewConfigLoader:
    """
    Classe para carregamento centralizado de configurações YAML das crews.
    
    Padroniza o carregamento de configurações e fornece fallbacks
    consistentes em caso de erro.
    """
    
    @staticmethod
    def load_yaml_config(config_path: str, config_name: str = "") -> Dict[str, Any]:
        """
        Carrega configuração YAML de forma segura com fallbacks.
        
        Args:
            config_path: Caminho para o arquivo YAML
            config_name: Nome da configuração (para logs)
            
        Returns:
            Dicionário com a configuração ou configuração padrão
        """
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as file:
                    config = yaml.safe_load(file)
                    if config is None:
                        print(f"Aviso: Arquivo YAML vazio: {config_path}")
                        return {}
                    return config
            else:
                print(f"Aviso: Arquivo de configuração não encontrado: {config_path}")
                return {}
        except yaml.YAMLError as e:
            print(f"Erro ao fazer parse do YAML {config_path}: {e}")
            return {}
        except Exception as e:
            print(f"Erro ao carregar configuração {config_name} de {config_path}: {e}")
            return {}
    
    @staticmethod
    def get_crew_config_path(crew_name: str, config_type: str) -> str:
        """
        Gera o caminho padrão para arquivos de configuração de crews.
        
        Args:
            crew_name: Nome da crew (ex: 'question_crew')
            config_type: Tipo de configuração ('agents' ou 'tasks')
            
        Returns:
            Caminho para o arquivo de configuração
        """
        # Determinar o diretório base do módulo crews
        current_dir = os.path.dirname(os.path.abspath(__file__))
        crews_dir = os.path.join(os.path.dirname(current_dir), 'crews')
        
        config_path = os.path.join(
            crews_dir,
            crew_name,
            'config',
            f'{config_type}.yaml'
        )
        
        return config_path
    
    @staticmethod
    def load_crew_config(crew_name: str, config_type: str) -> Dict[str, Any]:
        """
        Carrega configuração de uma crew específica.
        
        Args:
            crew_name: Nome da crew
            config_type: Tipo de configuração ('agents' ou 'tasks')
            
        Returns:
            Configuração da crew
        """
        config_path = CrewConfigLoader.get_crew_config_path(crew_name, config_type)
        return CrewConfigLoader.load_yaml_config(config_path, f"{crew_name}_{config_type}")

class CrewValidationHelper:
    """
    Classe para validações comuns utilizadas pelas crews.
    
    Centraliza validações de entrada, saída e integridade
    para garantir consistência entre crews.
    """
    
    @staticmethod
    def validate_crew_inputs(inputs: Dict[str, Any], required_fields: list) -> None:
        """
        Valida se os inputs do crew contêm todos os campos obrigatórios.
        
        Args:
            inputs: Inputs do crew
            required_fields: Lista de campos obrigatórios
            
        Raises:
            ValueError: Se algum campo obrigatório estiver ausente
        """
        missing_fields = [field for field in required_fields if field not in inputs]
        if missing_fields:
            raise ValueError(f"Campos obrigatórios ausentes nos inputs: {missing_fields}")
    
    @staticmethod
    def validate_questao_type_consistency(tipo_questao: str, tipo_peca: Optional[str] = None) -> None:
        """
        Valida consistência entre tipo de questão e tipo de peça.
        
        Args:
            tipo_questao: Tipo da questão
            tipo_peca: Tipo da peça (se aplicável)
            
        Raises:
            ValueError: Se houver inconsistência
        """
        if tipo_questao.lower() == 'peca' and not tipo_peca:
            raise ValueError("tipo_peca é obrigatório quando tipo_questao é 'peca'")
        
        if tipo_questao.lower() != 'peca' and tipo_peca:
            raise ValueError("tipo_peca só deve ser fornecido quando tipo_questao é 'peca'")
    
    @staticmethod
    def validate_agents_list(agents: list, crew_name: str) -> None:
        """
        Valida se a lista de agentes está corretamente inicializada.
        
        Args:
            agents: Lista de agentes
            crew_name: Nome da crew (para logs)
            
        Raises:
            ValueError: Se algum agente for None ou lista estiver vazia
        """
        if not agents:
            raise ValueError(f"Lista de agentes vazia para {crew_name}")
        
        none_agents = [i for i, agent in enumerate(agents) if agent is None]
        if none_agents:
            raise ValueError(f"Agentes não inicializados em {crew_name}: posições {none_agents}")
    
    @staticmethod
    def validate_tasks_list(tasks: list, crew_name: str) -> None:
        """
        Valida se a lista de tasks está corretamente inicializada.
        
        Args:
            tasks: Lista de tasks
            crew_name: Nome da crew (para logs)
            
        Raises:
            ValueError: Se alguma task for None ou lista estiver vazia
        """
        if not tasks:
            raise ValueError(f"Lista de tasks vazia para {crew_name}")
        
        none_tasks = [i for i, task in enumerate(tasks) if task is None]
        if none_tasks:
            raise ValueError(f"Tasks não inicializadas em {crew_name}: posições {none_tasks}")

# Funções utilitárias para compatibilidade com código existente
def create_condition_checker(crew_inputs: Optional[Dict[str, Any]] = None) -> CrewConditionChecker:
    """
    Cria um verificador de condições para uso em crews.
    
    Args:
        crew_inputs: Inputs do crew
        
    Returns:
        Instância do verificador de condições
    """
    return CrewConditionChecker(crew_inputs) 