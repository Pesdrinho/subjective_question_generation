"""
Seletor de prompts e quesitos baseado em configurações YAML.

Este módulo é responsável por carregar e selecionar os prompts e quesitos
corretos para cada tipo de questão e peça processual.
"""

import yaml
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List
import logging

try:
    from ..models.base import TipoQuestao, TipoPeca
except ImportError:
    from models.base import TipoQuestao, TipoPeca

# Configurar logger
logger = logging.getLogger(__name__)

class PromptSelector:
    """
    Seletor de prompts e quesitos baseado em configurações YAML.
    """
    
    def __init__(self):
        """Inicializa o seletor com o diretório base de configurações."""
        self.config_base_path = Path(__file__).parent
        self._cache_prompts = {}
        self._cache_quesitos = {}
        logger.info(f"🔧 PromptSelector inicializado com base em: {self.config_base_path}")
    
    def obter_quesitos_fixos(self, 
                           tipo_questao: TipoQuestao, 
                           tipo_peca: Optional[TipoPeca] = None) -> Tuple[Dict, list]:
        """
        Obtém os quesitos fixos e específicos baseado no tipo de questão.
        
        Args:
            tipo_questao: Tipo da questão
            tipo_peca: Tipo específico de peça (se aplicável)
            
        Returns:
            Tuple com (quesitos_fixos_dict, quesitos_especificos_list)
        """
        logger.info(f"🔄 Obtendo quesitos fixos para tipo: {tipo_questao.value}")
        if tipo_peca:
            logger.info(f"📄 Tipo de peça: {tipo_peca.value}")
        
        cache_key = f"{tipo_questao.value}_{tipo_peca.value if tipo_peca else 'none'}"
        
        if cache_key in self._cache_quesitos:
            logger.info("🔄 Usando quesitos do cache")
            return self._cache_quesitos[cache_key]
        
        # Carregar quesitos baseado no tipo
        if tipo_questao == TipoQuestao.PADRAO:
            quesitos_path = self.config_base_path / "padrao" / "quesitos_fixos.yaml"
        elif tipo_questao == TipoQuestao.PARECER:
            quesitos_path = self.config_base_path / "parecer" / "quesitos_fixos.yaml"
        elif tipo_questao == TipoQuestao.PECA:
            # Para PEÇA, usar base + especialização se existir
            quesitos_path = self.config_base_path / "peca" / "base" / "quesitos_fixos.yaml"
        else:
            raise ValueError(f"Tipo de questão não suportado: {tipo_questao}")
        
        logger.info(f"📂 Carregando quesitos de: {quesitos_path}")
        quesitos_data = self._carregar_yaml(quesitos_path)
        
        # Se for PEÇA e tiver tipo específico, mesclar com configurações específicas
        if tipo_questao == TipoQuestao.PECA and tipo_peca:
            logger.info(f"🔄 Mesclando com configurações específicas para: {tipo_peca.value}")
            quesitos_data = self._aplicar_especializacao_peca(quesitos_data, tipo_peca)
        
        quesitos_fixos = quesitos_data.get('quesitos_fixos', {})
        quesitos_especificos = quesitos_data.get('quesitos_especificos', [])
        
        logger.info(f"📋 Quesitos fixos encontrados: {list(quesitos_fixos.keys())}")
        logger.info(f"📋 Quesitos específicos encontrados: {len(quesitos_especificos)}")
        
        # Cache do resultado
        self._cache_quesitos[cache_key] = (quesitos_fixos, quesitos_especificos)
        
        return quesitos_fixos, quesitos_especificos
    
    def _carregar_yaml(self, file_path: Path) -> Dict[str, Any]:
        """Carrega arquivo YAML de forma segura."""
        try:
            if file_path.exists():
                with open(file_path, 'r', encoding='utf-8') as file:
                    data = yaml.safe_load(file) or {}
                logger.info(f"✅ Arquivo YAML carregado: {file_path.name}")
                return data
            logger.warning(f"⚠️ Arquivo não encontrado: {file_path}")
            return {}
        except Exception as e:
            logger.error(f"❌ Erro ao carregar YAML {file_path}: {e}")
            return {}
    
    def listar_tipos_peca_disponiveis(self) -> list:
        """Lista os tipos de peça que têm configurações específicas."""
        tipos_path = self.config_base_path / "peca" / "tipos"
        if not tipos_path.exists():
            logger.warning(f"⚠️ Diretório de tipos não encontrado: {tipos_path}")
            return []
        
        tipos = []
        for arquivo in tipos_path.glob("*.yaml"):
            tipos.append(arquivo.stem)
        
        logger.info(f"📋 Tipos de peça encontrados: {tipos}")
        return tipos
    
    def validar_configuracao(self, tipo_questao: TipoQuestao, tipo_peca: Optional[TipoPeca] = None) -> bool:
        """
        Valida se existe configuração para o tipo de questão e peça especificados.
        
        Returns:
            True se configuração válida, False caso contrário
        """
        logger.info(f"🔍 Validando configuração para tipo: {tipo_questao.value}")
        if tipo_peca:
            logger.info(f"📄 Tipo de peça: {tipo_peca.value}")
        
        try:
            # Tentar carregar prompt e quesitos
            self.obter_quesitos_fixos(tipo_questao, tipo_peca)
            logger.info("✅ Configuração validada com sucesso")
            return True
        except Exception as e:
            logger.error(f"❌ Erro ao validar configuração: {e}")
            return False


# Instância global do seletor
prompt_selector = PromptSelector() 