"""
Gerador de quesitos variáveis para questões jurídicas.

Este módulo é responsável por gerar quesitos de avaliação específicos
baseados no padrão de resposta de cada questão, utilizando LiteLLM.
"""

import json
import yaml
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from litellm import completion

try:
    from ..models.base import TipoQuestao, TipoPeca
    from ..logging.flow_logger import FlowLogger
    from ..utils.llms import gemini_flash
except ImportError:
    from models.base import TipoQuestao, TipoPeca
    from logging.flow_logger import FlowLogger
    from utils.llms import gemini_flash

# Configurar logger
logger = logging.getLogger(__name__)

class QuesitosGenerator:
    """
    Gerador de quesitos variáveis usando LiteLLM.
    """
    
    def __init__(self, logger: Optional[FlowLogger] = None):
        """
        Inicializa o gerador de quesitos.
        
        Args:
            logger: Logger para registrar operações
        """
        self.logger = logger or FlowLogger()
        self.prompts_path = Path(__file__).parent.parent / "prompts.yml"
        self._prompts_cache = None
    
    def _carregar_prompts(self) -> Dict[str, str]:
        """
        Carrega os prompts do arquivo prompts.yml.
        
        Returns:
            Dict com os prompts carregados
        """
        if self._prompts_cache is None:
            try:
                with open(self.prompts_path, 'r', encoding='utf-8') as file:
                    self._prompts_cache = yaml.safe_load(file)
                self.logger.info("✅ Prompts carregados com sucesso")
            except Exception as e:
                self.logger.error(f"❌ Erro ao carregar prompts: {e}")
                raise
        
        return self._prompts_cache
    
    def _obter_prompt_para_tipo(self, tipo_questao: TipoQuestao, tipo_peca: Optional[TipoPeca] = None) -> str:
        """
        Obtém o prompt correto para o tipo de questão.
        
        Args:
            tipo_questao: Tipo da questão
            tipo_peca: Tipo específico de peça (se aplicável)
            
        Returns:
            Prompt do sistema para geração de quesitos
        """
        prompts = self._carregar_prompts()
        
        if tipo_questao == TipoQuestao.PADRAO:
            prompt_key = "GERAR_QUESITOS_VARIAVEIS_PADRAO"
        elif tipo_questao == TipoQuestao.PARECER:
            prompt_key = "GERAR_QUESITOS_VARIAVEIS_PARECER"
        elif tipo_questao == TipoQuestao.PECA and tipo_peca:
            # Para peças, usar prompt específico do tipo
            prompt_key = f"GERAR_QUESITOS_VARIAVEIS_{tipo_peca.value.upper()}"
        else:
            raise ValueError(f"Tipo de questão não suportado: {tipo_questao} / {tipo_peca}")
        
        if prompt_key not in prompts:
            raise ValueError(f"Prompt não encontrado para: {prompt_key}")
        
        return prompts[prompt_key]
    
    def _validar_quantidade_quesitos(self, quesitos: List[Dict], tipo_questao: TipoQuestao) -> bool:
        """
        Valida se a quantidade de quesitos está correta.
        
        Args:
            quesitos: Lista de quesitos gerados
            tipo_questao: Tipo da questão
            
        Returns:
            True se quantidade correta, False caso contrário
        """
        quantidade_esperada = {
            TipoQuestao.PADRAO: 2,
            TipoQuestao.PARECER: 8,
            TipoQuestao.PECA: 8
        }
        
        esperada = quantidade_esperada.get(tipo_questao, 0)
        atual = len(quesitos)
        
        if atual != esperada:
            self.logger.warning(f"⚠️ Quantidade incorreta de quesitos: esperado {esperada}, recebido {atual}")
            return False
        
        return True
    
    def _validar_estrutura_quesito(self, quesito: Dict) -> bool:
        """
        Valida se um quesito tem a estrutura correta.
        
        Args:
            quesito: Dicionário com dados do quesito
            
        Returns:
            True se estrutura válida, False caso contrário
        """
        campos_obrigatorios = ["nome", "conceito_0", "conceito_1", "conceito_2", "conceito_3", "conceito_4"]
        
        for campo in campos_obrigatorios:
            if campo not in quesito or not quesito[campo]:
                self.logger.warning(f"⚠️ Campo obrigatório ausente ou vazio: {campo}")
                return False
        
        return True
    
    def gerar_quesitos_variaveis(
        self, 
        padrao_resposta: str,
        tipo_questao: TipoQuestao,
        tipo_peca: Optional[TipoPeca] = None,
        model: str = "openrouter/google/gemini-2.5-flash",
    ) -> List[Dict[str, str]]:
        """
        Gera quesitos variáveis baseados no padrão de resposta.
        
        Args:
            padrao_resposta: Padrão de resposta da questão
            tipo_questao: Tipo da questão
            tipo_peca: Tipo específico de peça (se aplicável)
            model: Modelo LLM a ser usado
            
        Returns:
            Lista de quesitos variáveis gerados
        """
        self.logger.info("🎯 Iniciando geração de quesitos variáveis")
        self.logger.info(f"📋 Tipo: {tipo_questao.value}")
        if tipo_peca:
            self.logger.info(f"📄 Peça: {tipo_peca.value}")
        
        try:
            # Obter prompt específico
            system_prompt = self._obter_prompt_para_tipo(tipo_questao, tipo_peca)
            
            # Preparar user prompt com padrão de resposta
            user_prompt = f"""
            Analise o seguinte padrão de resposta e gere os quesitos variáveis conforme instruções:

            **PADRÃO DE RESPOSTA:**
            {padrao_resposta}

            Gere os quesitos seguindo EXATAMENTE o formato JSON especificado nas instruções.
            """
            
            self.logger.info(f"🤖 Chamando LLM ({model}) para geração de quesitos")
            
            # Fazer chamada para LLM
            response = completion(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,  # Baixa temperatura para consistência
                max_tokens=2000
            )
            
            # Extrair conteúdo da resposta
            content = response.choices[0].message.content
            self.logger.info(f"📝 Resposta recebida do LLM ({len(content)} chars)")
            
            # Tentar extrair JSON da resposta
            try:
                # Limpar markdown se presente
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0]
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0]
                
                # Parse JSON
                resultado = json.loads(content.strip())
                
                if "quesitos_variaveis" not in resultado:
                    raise ValueError("Resposta não contém 'quesitos_variaveis'")
                
                quesitos = resultado["quesitos_variaveis"]
                
                # Validar quantidade
                if not self._validar_quantidade_quesitos(quesitos, tipo_questao):
                    raise ValueError("Quantidade de quesitos incorreta")
                
                # Validar estrutura de cada quesito
                for i, quesito in enumerate(quesitos):
                    if not self._validar_estrutura_quesito(quesito):
                        raise ValueError(f"Estrutura inválida no quesito {i+1}")
                
                self.logger.info(f"✅ {len(quesitos)} quesitos variáveis gerados com sucesso")
                return quesitos
                
            except json.JSONDecodeError as e:
                self.logger.error(f"❌ Erro ao fazer parse JSON: {e}")
                self.logger.error(f"🔍 Conteúdo recebido: {content[:500]}...")
                raise
                
        except Exception as e:
            self.logger.error(f"❌ Erro na geração de quesitos variáveis: {e}")
            raise
    
    def gerar_quesitos_fallback(self, tipo_questao: TipoQuestao) -> List[Dict[str, str]]:
        """
        Gera quesitos de fallback em caso de erro na geração via LLM.
        
        Args:
            tipo_questao: Tipo da questão
            
        Returns:
            Lista de quesitos de fallback
        """
        self.logger.warning("⚠️ Gerando quesitos de fallback")
        
        quantidade = 2 if tipo_questao == TipoQuestao.PADRAO else 8
        
        quesitos = []
        for i in range(quantidade):
            quesito = {
                "nome": f"Quesito Variável {i+1}",
                "conceito_0": "Não atende aos critérios mínimos",
                "conceito_1": "Atende parcialmente aos critérios",
                "conceito_2": "Atende adequadamente aos critérios",
                "conceito_3": "Atende bem aos critérios",
                "conceito_4": "Atende exemplarmente aos critérios"
            }
            quesitos.append(quesito)
        
        return quesitos


# Instância global para uso no fluxo
quesitos_generator = QuesitosGenerator() 