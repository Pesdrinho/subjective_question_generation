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
import re


from ..models.schemas import TipoQuestao, TipoPeca
from ..flow_logging.flow_logger import FlowLogger
from ..utils.llms import gemini_flash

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
        ✅ CORRIGIDO: Valida se a quantidade de quesitos está dentro do range aceitável.
        
        Args:
            quesitos: Lista de quesitos gerados
            tipo_questao: Tipo da questão
            
        Returns:
            True se quantidade aceitável, False caso contrário
        """
        # ✅ VALIDAÇÃO FLEXÍVEL: Range em vez de número exato
        ranges_aceitos = {
            TipoQuestao.PADRAO: (2, 2),      # Exato: 2 quesitos
            TipoQuestao.PARECER: (6, 8),     # Range: 6-8 quesitos  
            TipoQuestao.PECA: (6, 8)         # Range: 6-8 quesitos
        }
        
        range_min, range_max = ranges_aceitos.get(tipo_questao, (0, 0))
        atual = len(quesitos)
        
        if not (range_min <= atual <= range_max):
            self.logger.warning(f"⚠️ Quantidade de quesitos fora do range: esperado {range_min}-{range_max}, recebido {atual}")
            return False
        
        self.logger.info(f"✅ Quantidade de quesitos válida: {atual} (range: {range_min}-{range_max})")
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
            
            # ✅ PARSE ROBUSTO COM MÚLTIPLAS ESTRATÉGIAS
            try:
                self.logger.info("🔧 Aplicando parse robusto")
                quesitos = self._parse_resposta_llm_robusto(content)
                
                if not quesitos:
                    raise ValueError("Parse robusto falhou para todos os métodos")
                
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
    
    def _parse_resposta_llm_robusto(self, content: str) -> List[Dict[str, str]]:
        """
        ✅ Parse robusto com múltiplas estratégias para resposta do LLM.
        """
        
        self.logger.info("🔧 Iniciando parse robusto da resposta LLM")
        
        # ✅ ESTRATÉGIA 1: Parse JSON direto
        try:
            # Limpar markdown primeiro
            cleaned_content = content
            if "```json" in content:
                cleaned_content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                cleaned_content = content.split("```")[1].split("```")[0]
            
            resultado = json.loads(cleaned_content.strip())
            if "quesitos_variaveis" in resultado:
                quesitos = resultado["quesitos_variaveis"]
                self.logger.info(f"✅ Parse JSON direto bem-sucedido: {len(quesitos)} quesitos")
                return self._validar_quesitos(quesitos)
        except json.JSONDecodeError as e:
            self.logger.warning(f"⚠️ Estratégia 1 falhou: {e}")
        
        # ✅ ESTRATÉGIA 2: Limpar e tentar novamente
        try:
            content_limpo = self._limpar_json_malformado(content)
            resultado = json.loads(content_limpo)
            if "quesitos_variaveis" in resultado:
                quesitos = resultado["quesitos_variaveis"]
                self.logger.info(f"✅ Parse com limpeza bem-sucedido: {len(quesitos)} quesitos")
                return self._validar_quesitos(quesitos)
        except json.JSONDecodeError as e:
            self.logger.warning(f"⚠️ Estratégia 2 falhou: {e}")
        
        # ✅ ESTRATÉGIA 3: Extrair via regex
        try:
            quesitos = self._extrair_quesitos_via_regex(content)
            if quesitos:
                self.logger.info(f"✅ Parse via regex bem-sucedido: {len(quesitos)} quesitos")
                return quesitos
        except Exception as e:
            self.logger.warning(f"⚠️ Estratégia 3 falhou: {e}")
        
        self.logger.error("❌ Todas as estratégias de parse falharam")
        return []
    
    def _limpar_json_malformado(self, content: str) -> str:
        """Limpa JSON malformado comum."""
        
        content = content.strip()
        
        # Encontrar início e fim do JSON
        inicio = content.find('{')
        if inicio == -1:
            return content
        
        # Procurar fechamento do JSON principal
        contador = 0
        pos_final = len(content)
        
        for i, char in enumerate(content[inicio:], inicio):
            if char == '{':
                contador += 1
            elif char == '}':
                contador -= 1
                if contador == 0:
                    pos_final = i + 1
                    break
        
        content_limpo = content[inicio:pos_final]
        
        # Corrigir strings quebradas comuns
        content_limpo = re.sub(r'",\s*}', '"}', content_limpo)
        content_limpo = re.sub(r'",\s*]', '"]', content_limpo)
        
        return content_limpo
    
    def _extrair_quesitos_via_regex(self, content: str) -> List[Dict[str, str]]:
        """Extrai quesitos usando regex quando JSON falha."""
        
        quesitos = []
        
        # Padrão para encontrar quesitos
        padrao_quesito = r'"nome":\s*"([^"]+)"'
        padrao_conceito = r'"conceito_(\d)":\s*"([^"]*)"'
        
        nomes = re.findall(padrao_quesito, content)
        
        for nome in nomes:
            quesito = {"nome": nome}
            
            # Encontrar seção deste quesito
            inicio = content.find(f'"nome": "{nome}"')
            if inicio == -1:
                continue
                
            # Procurar próximo quesito ou fim
            proximo = content.find('"nome":', inicio + 1)
            if proximo == -1:
                secao = content[inicio:]
            else:
                secao = content[inicio:proximo]
            
            # Extrair conceitos
            conceitos = re.findall(padrao_conceito, secao)
            for numero, texto in conceitos:
                quesito[f"conceito_{numero}"] = texto
            
            # Validar que tem conceitos suficientes
            if len([k for k in quesito.keys() if k.startswith("conceito_")]) >= 3:
                quesitos.append(quesito)
        
        return quesitos
    
    def _validar_quesitos(self, quesitos: List[Dict]) -> List[Dict[str, str]]:
        """Valida e limpa quesitos extraídos."""
        
        quesitos_validos = []
        
        for quesito in quesitos:
            if not isinstance(quesito, dict):
                continue
                
            if "nome" not in quesito:
                continue
            
            # Garantir que tem pelo menos conceito_0 a conceito_2
            conceitos_obrigatorios = ["conceito_0", "conceito_1", "conceito_2"]
            if not all(c in quesito for c in conceitos_obrigatorios):
                # Completar conceitos faltantes
                for i in range(5):
                    key = f"conceito_{i}"
                    if key not in quesito:
                        quesito[key] = f"Conceito {i} não especificado"
            
            # Converter tudo para string
            quesito_str = {str(k): str(v) for k, v in quesito.items()}
            quesitos_validos.append(quesito_str)
        
        return quesitos_validos


# Instância global para uso no fluxo
quesitos_generator = QuesitosGenerator() 