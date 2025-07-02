"""
Sistema de seleção condicional de prompts para questões jurídicas.

Este módulo implementa a lógica condicional para selecionar prompts específicos
baseados no tipo de questão e tipo de peça, eliminando a necessidade de 
tasks condicionais complexas.
"""

import yaml
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
try:
    from ..models.base import TipoQuestao, TipoPeca
except ImportError:
    from models.base import TipoQuestao, TipoPeca

class PromptSelector:
    """
    Seletor de prompts baseado em configurações modulares.
    
    Implementa sistema condicional para selecionar prompts específicos
    para cada tipo de questão e peça.
    """
    
    def __init__(self):
        """Inicializa o seletor com o caminho base das configurações."""
        self.config_base_path = Path(__file__).parent
        self._cache_prompts = {}
        self._cache_quesitos = {}
    
    def obter_prompt_usuario(self, 
                           disciplina: str, 
                           tipo_questao: TipoQuestao, 
                           tipo_peca: Optional[TipoPeca] = None,
                           task_name: str = "gerar_perguntas_estruturadas") -> str:
        """
        Obtém o prompt completo do usuário baseado no tipo de questão e peça.
        
        Args:
            disciplina: Disciplina jurídica
            tipo_questao: Tipo da questão (PADRAO, PARECER, PECA)
            tipo_peca: Tipo específico de peça (se questão for PECA)
            task_name: Nome da task (gerar_texto_apoio ou gerar_perguntas_estruturadas)
            
        Returns:
            Prompt completo formatado para envio ao LLM
        """
        # 1. Selecionar prompt base baseado no tipo de questão
        if tipo_questao == TipoQuestao.PADRAO:
            prompt = self._carregar_prompt_padrao(task_name)
        elif tipo_questao == TipoQuestao.PARECER:
            prompt = self._carregar_prompt_parecer(task_name)
        elif tipo_questao == TipoQuestao.PECA:
            prompt = self._carregar_prompt_peca(task_name, tipo_peca)
        else:
            raise ValueError(f"Tipo de questão não suportado: {tipo_questao}")
        
        # 2. Formatar com variáveis específicas - usando replace seguro para evitar conflito com JSON
        prompt_formatado = prompt.replace('{disciplina}', disciplina)
        if tipo_questao:
            prompt_formatado = prompt_formatado.replace('{tipo_questao}', tipo_questao.value)
        if tipo_peca:
            prompt_formatado = prompt_formatado.replace('{tipo_peca}', tipo_peca.value)
        
        return prompt_formatado
    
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
        cache_key = f"{tipo_questao.value}_{tipo_peca.value if tipo_peca else 'none'}"
        
        if cache_key in self._cache_quesitos:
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
        
        quesitos_data = self._carregar_yaml(quesitos_path)
        
        # Se for PEÇA e tiver tipo específico, mesclar com configurações específicas
        if tipo_questao == TipoQuestao.PECA and tipo_peca:
            quesitos_data = self._aplicar_especializacao_peca(quesitos_data, tipo_peca)
        
        quesitos_fixos = quesitos_data.get('quesitos_fixos', {})
        quesitos_especificos = quesitos_data.get('quesitos_especificos', [])
        
        # Cache do resultado
        self._cache_quesitos[cache_key] = (quesitos_fixos, quesitos_especificos)
        
        return quesitos_fixos, quesitos_especificos
    
    def _carregar_prompt_padrao(self, task_name: str) -> str:
        """Carrega prompt para questões PADRÃO."""
        cache_key = f"padrao_{task_name}"
        if cache_key in self._cache_prompts:
            return self._cache_prompts[cache_key]
        
        prompts_path = self.config_base_path / "padrao" / "prompts.yaml"
        prompts_data = self._carregar_yaml(prompts_path)
        
        prompt = prompts_data.get(task_name, "")
        self._cache_prompts[cache_key] = prompt
        return prompt
    
    def _carregar_prompt_parecer(self, task_name: str) -> str:
        """Carrega prompt para questões PARECER."""
        cache_key = f"parecer_{task_name}"
        if cache_key in self._cache_prompts:
            return self._cache_prompts[cache_key]
        
        prompts_path = self.config_base_path / "parecer" / "prompts.yaml"
        prompts_data = self._carregar_yaml(prompts_path)
        
        prompt = prompts_data.get(task_name, "")
        self._cache_prompts[cache_key] = prompt
        return prompt
    
    def _carregar_prompt_peca(self, task_name: str, tipo_peca: Optional[TipoPeca] = None) -> str:
        """Carrega prompt para questões PEÇA, com especialização se aplicável."""
        cache_key = f"peca_{task_name}_{tipo_peca.value if tipo_peca else 'base'}"
        if cache_key in self._cache_prompts:
            return self._cache_prompts[cache_key]
        
        # Carregar prompt base
        prompts_path = self.config_base_path / "peca" / "base" / "prompts.yaml"
        prompts_data = self._carregar_yaml(prompts_path)
        prompt_base = prompts_data.get(task_name, "")
        
        # Se tiver tipo específico de peça, aplicar especialização
        if tipo_peca:
            prompt_final = self._aplicar_especializacao_prompt_peca(prompt_base, tipo_peca, task_name)
        else:
            prompt_final = prompt_base
        
        self._cache_prompts[cache_key] = prompt_final
        return prompt_final
    
    def _aplicar_especializacao_prompt_peca(self, prompt_base: str, tipo_peca: TipoPeca, task_name: str = None) -> str:
        """Aplica especialização de prompt para tipo específico de peça."""
        try:
            peca_config_path = self.config_base_path / "peca" / "tipos" / f"{tipo_peca.value}.yaml"
            if peca_config_path.exists():
                peca_data = self._carregar_yaml(peca_config_path)
                
                # Para answer_crew, usar prompt específico de padrão de resposta se existir
                if task_name == "gerar_padrao_resposta":
                    prompt_especifico = peca_data.get('gerar_padrao_resposta_especifico', '')
                else:
                    prompt_especifico = peca_data.get('prompt_especifico', '')
                
                if prompt_especifico:
                    # Mesclar prompt base com instruções específicas
                    return f"{prompt_base}\n\n{prompt_especifico}"
            
            return prompt_base
        except Exception:
            # Se falhar, retornar prompt base
            return prompt_base
    
    def _aplicar_especializacao_peca(self, quesitos_base: Dict, tipo_peca: TipoPeca) -> Dict:
        """Aplica especialização de quesitos para tipo específico de peça."""
        try:
            peca_config_path = self.config_base_path / "peca" / "tipos" / f"{tipo_peca.value}.yaml"
            if peca_config_path.exists():
                peca_data = self._carregar_yaml(peca_config_path)
                
                # Mesclar quesitos adicionais se existirem
                quesitos_adicionais = peca_data.get('quesitos_adicionais', [])
                if quesitos_adicionais:
                    quesitos_base['quesitos_especificos'].extend(quesitos_adicionais)
                
            return quesitos_base
        except Exception:
            # Se falhar, retornar base
            return quesitos_base
    
    def _carregar_yaml(self, file_path: Path) -> Dict[str, Any]:
        """Carrega arquivo YAML de forma segura."""
        try:
            if file_path.exists():
                with open(file_path, 'r', encoding='utf-8') as file:
                    return yaml.safe_load(file) or {}
            return {}
        except Exception:
            return {}
    
    def listar_tipos_peca_disponiveis(self) -> list:
        """Lista os tipos de peça que têm configurações específicas."""
        tipos_path = self.config_base_path / "peca" / "tipos"
        if not tipos_path.exists():
            return []
        
        tipos = []
        for arquivo in tipos_path.glob("*.yaml"):
            tipos.append(arquivo.stem)
        return tipos
    
    def validar_configuracao(self, tipo_questao: TipoQuestao, tipo_peca: Optional[TipoPeca] = None) -> bool:
        """
        Valida se existe configuração para o tipo de questão e peça especificados.
        
        Returns:
            True se configuração válida, False caso contrário
        """
        try:
            # Tentar carregar prompt e quesitos
            self.obter_prompt_usuario("teste", tipo_questao, tipo_peca)
            self.obter_quesitos_fixos(tipo_questao, tipo_peca)
            return True
        except Exception:
            return False


# Instância global do seletor
prompt_selector = PromptSelector() 