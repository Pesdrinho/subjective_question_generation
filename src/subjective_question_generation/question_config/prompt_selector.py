"""
Seletor modular de prompts e quesitos para questões jurídicas.

Sistema unificado que carrega prompts e quesitos baseado no tipo de questão
e tipo de peça processual específica.
"""

import importlib
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import yaml
from loguru import logger

from ..models.schemas import TipoPeca, TipoQuestao


class PromptSelector:
    """
    Seletor modular de prompts e quesitos para questões jurídicas.
    
    Estrutura de diretórios:
    - question_config/padrao/
    - question_config/parecer/  
    - question_config/peca/{tipo_peca}/
    
    Cada diretório contém:
    - prompts.yaml (prompts para geração de conteúdo)
    - quesitos_fixos.yaml (quesitos de avaliação)
    """
    
    def __init__(self):
        """Inicializa o seletor com o caminho base das configurações."""
        self.config_base_path = Path(__file__).parent
        logger.info(f"📁 PromptSelector inicializado. Base: {self.config_base_path}")
    
    def obter_prompts_completos(self, 
                               tipo_questao: TipoQuestao, 
                               tipo_peca: Optional[TipoPeca] = None) -> Dict[str, Any]:
        """
        Obtém todos os PromptTemplates necessários para geração de conteúdo.
        
        Args:
            tipo_questao: Tipo da questão (PADRAO, PARECER, PECA)
            tipo_peca: Tipo específico de peça (se questão for PECA)
            
        Returns:
            Dict com config contendo templates e metadados
        """
        logger.info(f"🔍 Obtendo prompts para tipo: {tipo_questao.value}")
        if tipo_peca:
            logger.info(f"⚖️ Tipo de peça: {tipo_peca.value}")
        
        # Carregar módulo de prompts
        prompts_module = self._carregar_modulo_prompts(tipo_questao, tipo_peca)
        
        # Obter configuração do módulo
        config = prompts_module.get_prompts_config()
        
        # Log das configurações carregadas
        numero_perguntas = config.get("numero_perguntas", "não configurado")
        numero_quesitos_variaveis = config.get("numero_quesitos_variaveis", "não configurado")
        logger.info(f"📊 Número de perguntas: {numero_perguntas}")
        logger.info(f"📊 Número de quesitos variáveis: {numero_quesitos_variaveis}")
        
        logger.info("✅ Configuração de prompts carregada com sucesso")
        return config
    
    def obter_config_prompts(self,
                            tipo_questao: TipoQuestao,
                            tipo_peca: Optional[TipoPeca] = None) -> Dict[str, int]:
        """
        Obtém as configurações numéricas dos prompts.
        
        Args:
            tipo_questao: Tipo da questão
            tipo_peca: Tipo específico de peça (se aplicável)
            
        Returns:
            Dict com numero_perguntas e numero_quesitos_variaveis
        """
        logger.info(f"🔍 Obtendo configurações para tipo: {tipo_questao.value}")
        
        # Carregar módulo de prompts
        prompts_module = self._carregar_modulo_prompts(tipo_questao, tipo_peca)
        
        # Obter configuração do módulo
        config = prompts_module.get_prompts_config()
        
        return {
            "numero_perguntas": config.get("numero_perguntas", 1),
            "numero_quesitos_variaveis": config.get("numero_quesitos_variaveis", 2)
        }
    
    def obter_quesitos_fixos(self, 
                           tipo_questao: TipoQuestao, 
                           tipo_peca: Optional[TipoPeca] = None) -> Tuple[Dict[str, Any], list]:
        """
        Obtém quesitos fixos e específicos para um tipo de questão.
        
        Args:
            tipo_questao: Tipo da questão
            tipo_peca: Tipo específico de peça (se aplicável)
            
        Returns:
            Tuple com (quesitos_fixos_dict, quesitos_especificos_list)
        """
        logger.info(f"📋 Obtendo quesitos para tipo: {tipo_questao.value}")
        if tipo_peca:
            logger.info(f"⚖️ Tipo de peça: {tipo_peca.value}")
        
        # Determinar caminho do arquivo de quesitos
        quesitos_path = self._obter_caminho_quesitos(tipo_questao, tipo_peca)
        
        # Carregar quesitos
        quesitos_data = self._carregar_yaml(quesitos_path)
        
        # Extrair quesitos fixos e específicos
        quesitos_fixos = quesitos_data.get("quesitos_fixos", {})
        quesitos_especificos = quesitos_data.get("quesitos_especificos", [])
        
        logger.info(f"✅ Quesitos carregados: {len(quesitos_fixos)} fixos, {len(quesitos_especificos)} específicos")
        return quesitos_fixos, quesitos_especificos
    
    def _obter_caminho_modulo(self, 
                              tipo_questao: TipoQuestao, 
                              tipo_peca: Optional[TipoPeca] = None) -> str:
        """
        Determina o caminho do módulo de prompts baseado no tipo.
        
        Args:
            tipo_questao: Tipo da questão
            tipo_peca: Tipo de peça (opcional)
            
        Returns:
            String com caminho do módulo Python
        """
        # Derivado do próprio módulo, não escrito à mão.
        #
        # Antes era o literal "src.subjective_question_generation.question_config",
        # que só resolve quando a RAIZ DO REPOSITÓRIO está no sys.path — algo
        # que acontece por acaso quando se roda a partir da raiz, e falha com
        # "No module named 'src'" em qualquer outro ponto de entrada (scripts/,
        # pacote instalado, ferramenta rodando de outro diretório).
        base_module = __package__

        if tipo_questao == TipoQuestao.PADRAO:
            return f"{base_module}.padrao.prompts"
        
        elif tipo_questao == TipoQuestao.PARECER:
            return f"{base_module}.parecer.prompts"
        
        elif tipo_questao == TipoQuestao.PECA:
            # Para PEÇA, usar o tipo específico diretamente
            if tipo_peca:
                return f"{base_module}.peca.{tipo_peca.value}.prompts"
            else:
                # Fallback para peticao_inicial se não especificado
                return f"{base_module}.peca.peticao_inicial.prompts"
        
        else:
            # Fallback para padrão
            return f"{base_module}.padrao.prompts"
    
    def _carregar_modulo_prompts(self,
                                 tipo_questao: TipoQuestao,
                                 tipo_peca: Optional[TipoPeca] = None):
        """
        Carrega dinamicamente o módulo de prompts.
        
        Args:
            tipo_questao: Tipo da questão
            tipo_peca: Tipo de peça (opcional)
            
        Returns:
            Módulo Python com os prompts
        """
        module_path = self._obter_caminho_modulo(tipo_questao, tipo_peca)
        
        try:
            logger.debug(f"🔍 Carregando módulo: {module_path}")
            module = importlib.import_module(module_path)
            logger.debug(f"✅ Módulo carregado com sucesso: {module_path}")
            return module
        except Exception as e:
            logger.error(f"❌ Erro ao carregar módulo {module_path}: {e}")
            raise
    
    def _obter_caminho_prompts(self, 
                              tipo_questao: TipoQuestao, 
                              tipo_peca: Optional[TipoPeca] = None) -> Path:
        """
        Determina o caminho do arquivo de prompts YAML baseado no tipo.
        DEPRECATED: Mantido apenas para compatibilidade com quesitos.
        
        Args:
            tipo_questao: Tipo da questão
            tipo_peca: Tipo de peça (opcional)
            
        Returns:
            Path para o arquivo de prompts
        """
        if tipo_questao == TipoQuestao.PADRAO:
            return self.config_base_path / "padrao" / "prompts.yaml"
        
        elif tipo_questao == TipoQuestao.PARECER:
            return self.config_base_path / "parecer" / "prompts.yaml"
        
        elif tipo_questao == TipoQuestao.PECA:
            # Para PEÇA, usar o tipo específico diretamente
            if tipo_peca:
                return self.config_base_path / "peca" / tipo_peca.value / "prompts.yaml"
            else:
                # Fallback para peticao_inicial se não especificado
                return self.config_base_path / "peca" / "peticao_inicial" / "prompts.yaml"
        
        else:
            # Fallback para padrão
            return self.config_base_path / "padrao" / "prompts.yaml"
    
    def _obter_caminho_quesitos(self, 
                               tipo_questao: TipoQuestao, 
                               tipo_peca: Optional[TipoPeca] = None) -> Path:
        """
        Determina o caminho do arquivo de quesitos baseado no tipo.
        
        Args:
            tipo_questao: Tipo da questão
            tipo_peca: Tipo de peça (opcional)
            
        Returns:
            Path para o arquivo de quesitos
        """
        if tipo_questao == TipoQuestao.PADRAO:
            return self.config_base_path / "padrao" / "quesitos_fixos.yaml"
        
        elif tipo_questao == TipoQuestao.PARECER:
            return self.config_base_path / "parecer" / "quesitos_fixos.yaml"
        
        elif tipo_questao == TipoQuestao.PECA:
            # Para PEÇA, usar o tipo específico diretamente
            if tipo_peca:
                return self.config_base_path / "peca" / tipo_peca.value / "quesitos_fixos.yaml"
            else:
                # Fallback para peticao_inicial se não especificado
                return self.config_base_path / "peca" / "peticao_inicial" / "quesitos_fixos.yaml"
        
        else:
            # Fallback para padrão
            return self.config_base_path / "padrao" / "quesitos_fixos.yaml"
    
    def _carregar_yaml(self, caminho: Path) -> Dict[str, Any]:
        """
        Carrega arquivo YAML com tratamento de erro.
        
        Args:
            caminho: Caminho para o arquivo YAML
            
        Returns:
            Dados carregados do YAML
        """
        try:
            if not caminho.exists():
                logger.error(f"❌ Arquivo não encontrado: {caminho}")
                return {}
            
            with open(caminho, 'r', encoding='utf-8') as file:
                data = yaml.safe_load(file) or {}
            
            # ✅ CORREÇÃO: Limpar chaves malformadas do YAML
            data_limpo = {}
            for key, value in data.items():
                # Limpar chave de quebras de linha e caracteres problemáticos
                clean_key = key.strip().replace('\n', '').replace('\r', '').strip('"').strip("'")
                data_limpo[clean_key] = value
                
                # Log se a chave foi modificada
                if clean_key != key:
                    logger.warning(f"🔧 Chave YAML corrigida: '{key}' -> '{clean_key}'")
            
            logger.debug(f"✅ YAML carregado: {caminho} ({len(data_limpo)} chaves)")
            logger.debug(f"🔍 Chaves encontradas: {list(data_limpo.keys())}")
            
            return data_limpo
            
        except Exception as e:
            logger.error(f"❌ Erro ao carregar YAML {caminho}: {e}")
            return {}
    
    def _extrair_prompt_seguro(self, dados: Dict[str, Any], chave: str) -> str:
        """
        Extrai prompt de forma segura com fallbacks apropriados.
        
        Args:
            dados: Dados do YAML
            chave: Chave do prompt a extrair
            
        Returns:
            Prompt extraído ou prompt padrão se não encontrado
        """
        prompt = dados.get(chave, "")
        
        if not prompt:
            # Fallbacks por tipo de prompt
            fallbacks = {
                'gerar_texto_apoio': 'Gere um texto de apoio contextualizado para a questão jurídica solicitada.',
                'gerar_perguntas': 'Elabore perguntas estruturadas baseadas no texto de apoio fornecido.',
                'gerar_padrao_resposta': 'Elabore um padrão de resposta técnico e detalhado para a questão jurídica fornecida.',
                'gerar_quesitos_variaveis': 'Gere quesitos de avaliação específicos baseados no padrão de resposta fornecido.'
            }
            
            prompt = fallbacks.get(chave, f"Prompt não configurado para: {chave}")
            logger.warning(f"⚠️ Prompt '{chave}' não encontrado, usando fallback")
        
        return prompt
    
    def listar_tipos_peca_disponiveis(self) -> list:
        """
        Lista os tipos de peça que têm configurações disponíveis.
        
        Returns:
            Lista com os tipos de peça configurados
        """
        peca_dir = self.config_base_path / "peca"
        
        if not peca_dir.exists():
            logger.warning("⚠️ Diretório de peças não encontrado")
            return []
        
        tipos = []
        for item in peca_dir.iterdir():
            if item.is_dir() and (item / "prompts.yaml").exists():
                tipos.append(item.name)
        
        logger.info(f"📋 Tipos de peça disponíveis: {tipos}")
        return tipos
    
    def validar_configuracao(self, 
                           tipo_questao: TipoQuestao, 
                           tipo_peca: Optional[TipoPeca] = None) -> bool:
        """
        Valida se existe configuração completa para o tipo especificado.
        
        Args:
            tipo_questao: Tipo da questão
            tipo_peca: Tipo específico de peça (se aplicável)
            
        Returns:
            True se configuração válida, False caso contrário
        """
        try:
            prompts_path = self._obter_caminho_prompts(tipo_questao, tipo_peca)
            quesitos_path = self._obter_caminho_quesitos(tipo_questao, tipo_peca)
            
            prompts_existe = prompts_path.exists()
            quesitos_existe = quesitos_path.exists()
            
            if prompts_existe and quesitos_existe:
                logger.info("✅ Configuração válida encontrada")
                return True
            else:
                logger.error(f"❌ Configuração incompleta - Prompts: {prompts_existe}, Quesitos: {quesitos_existe}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Erro ao validar configuração: {e}")
            return False


# Instância global do seletor para compatibilidade
prompt_selector = PromptSelector()
