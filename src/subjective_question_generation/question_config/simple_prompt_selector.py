"""
Seletor de prompts simplificado para questões jurídicas.

Sistema condicional simples para selecionar prompts baseado no tipo de questão.
"""

import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from ..models.schemas import TipoQuestao, TipoPeca

class SimplePromptSelector:
    """
    Seletor de prompts simplificado baseado na estrutura question_config.
    """
    
    def __init__(self):
        """Inicializa o seletor com o caminho base das configurações."""
        self.config_base_path = Path(__file__).parent
    
    def obter_prompts_para_crews(self, 
                               tipo_questao: TipoQuestao, 
                               tipo_peca: Optional[TipoPeca] = None) -> Dict[str, str]:
        """
        Obtém os prompts para as crews baseado no tipo de questão e peça.
        
        Args:
            tipo_questao: Tipo da questão (PADRAO, PARECER, PECA)
            tipo_peca: Tipo específico de peça (se questão for PECA)
            
        Returns:
            Dict contendo os prompts para question_crew e answer_crew
        """
        # Para PECA, tentar primeiro arquivo específico, depois base
        if tipo_questao == TipoQuestao.PECA and tipo_peca:
            especifico_path = self.config_base_path / "peca" / "tipos" / f"{tipo_peca.value}.yaml"
            if especifico_path.exists():
                prompts_especificos = self._carregar_yaml(especifico_path)
                
                # Verificar se tem os prompts necessários
                question_prompt = self._extrair_prompt_question(prompts_especificos)
                answer_prompt = self._extrair_prompt_answer(prompts_especificos)
                
                if question_prompt and answer_prompt:
                    return {
                        'question_crew_prompt': question_prompt,
                        'answer_crew_prompt': answer_prompt
                    }
        
        # Fallback para arquivos principais
        prompts_path = self._obter_caminho_prompts(tipo_questao, tipo_peca)
        prompts_data = self._carregar_yaml(prompts_path)
        
        return {
            'question_crew_prompt': self._extrair_prompt_question(prompts_data),
            'answer_crew_prompt': self._extrair_prompt_answer(prompts_data)
        }
    
    def _extrair_prompt_question(self, prompts_data: Dict[str, Any]) -> str:
        """
        Extrai prompt para Question Crew de forma flexível.
        
        Args:
            prompts_data: Dados do arquivo YAML
            
        Returns:
            Prompt para Question Crew
        """
        # Tentar diferentes chaves possíveis
        chaves_possiveis = [
            'gerar_texto_apoio',
            'prompt_especifico',
            'gerar_situacao_fatos',
            'gerar_contexto'
        ]
        
        for chave in chaves_possiveis:
            if chave in prompts_data and prompts_data[chave]:
                return prompts_data[chave]
        
        return 'Gere um texto de apoio contextualizado para a questão jurídica solicitada.'
    
    def _extrair_prompt_answer(self, prompts_data: Dict[str, Any]) -> str:
        """
        Extrai prompt para Answer Crew de forma flexível.
        
        Args:
            prompts_data: Dados do arquivo YAML
            
        Returns:
            Prompt para Answer Crew
        """
        # Tentar diferentes chaves possíveis
        chaves_possiveis = [
            'gerar_padrao_resposta',
            'gerar_padrao_resposta_especifico',
            'elaborar_resposta',
            'gerar_resposta'
        ]
        
        for chave in chaves_possiveis:
            if chave in prompts_data and prompts_data[chave]:
                return prompts_data[chave]
        
        return 'Elabore um padrão de resposta técnico e detalhado para a questão jurídica fornecida.'
    
    def _obter_caminho_prompts(self, 
                              tipo_questao: TipoQuestao, 
                              tipo_peca: Optional[TipoPeca] = None) -> Path:
        """
        Determina o caminho do arquivo de prompts baseado no tipo.
        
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
            # Para PECA, usar sempre base (fallback)
            return self.config_base_path / "peca" / "base" / "prompts.yaml"
        
        else:
            # Fallback para padrão
            return self.config_base_path / "padrao" / "prompts.yaml"
    
    def _carregar_yaml(self, caminho: Path) -> Dict[str, Any]:
        """
        Carrega arquivo YAML de forma segura.
        
        Args:
            caminho: Caminho do arquivo YAML
            
        Returns:
            Dados do arquivo ou dict vazio se erro
        """
        try:
            if caminho.exists():
                with open(caminho, 'r', encoding='utf-8') as file:
                    return yaml.safe_load(file) or {}
            else:
                print(f"Arquivo não encontrado: {caminho}")
                return {}
        except Exception as e:
            print(f"Erro ao carregar {caminho}: {e}")
            return {}

# Instância global para uso no fluxo
simple_prompt_selector = SimplePromptSelector() 