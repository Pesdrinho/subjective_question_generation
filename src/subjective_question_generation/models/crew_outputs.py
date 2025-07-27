"""
Modelos de output específicos para cada crew do sistema.

Este módulo define os outputs padronizados que cada crew deve produzir,
facilitando a transmissão de dados entre as etapas do fluxo.
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime

from .base import TopicoAvaliacao

class QuestionCrewOutput(BaseModel):
    """
    Output da Question Crew - responsável pela geração inicial da questão.
    
    Esta crew produz o texto de apoio, perguntas iniciais e contexto
    necessário para as próximas etapas do fluxo.
    """
    # Identificação e contexto
    disciplina: str = Field(
        description="A disciplina jurídica abordada na questão"
    )
    
    # Conteúdo principal
    texto_apoio: str = Field(
        description="Texto de apoio para contextualizar a questão"
    )
    tipo_texto_apoio: str = Field(
        description="Tipo do texto de apoio (situação hipotética, texto doutrinário ou evento contextualizador)"
    )
    perguntas: List[str] = Field(
        description="Lista de perguntas que compõem o núcleo da questão"
    )
    
    # Metadados de avaliação
    topicos_avaliacao: List[TopicoAvaliacao] = Field(
        description="Tópicos e subtópicos abordados na questão de forma estruturada",
        default_factory=list
    )
    
    # Metadados de execução
    timestamp: datetime = Field(
        description="Timestamp de quando o output foi gerado",
        default_factory=datetime.now
    )
    tokens_utilizados: Optional[int] = Field(
        description="Número de tokens utilizados na geração",
        default=None
    )

class AnswerCrewOutput(BaseModel):
    """
    Output da Answer Crew - responsável pela geração do padrão de resposta.
    
    Esta crew produz o padrão de resposta técnico e detalhado para a questão.
    """
    padrao_resposta: str = Field(
        description="Padrão de resposta técnico e detalhado para a questão"
    )

# FormatterCrewOutput REMOVIDO - substituído por formatação determinística
# Agora usamos formatador_deterministico.py que retorna QuestaoJuridica diretamente 