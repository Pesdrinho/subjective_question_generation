"""
Modelos de entrada e saída para o Flow conforme documentação CrewAI.
"""

from typing import Optional
from pydantic import BaseModel, Field
from .base import TipoQuestao, TipoPeca

class FlowInput(BaseModel):
    """
    Input padronizado para o Flow conforme documentação CrewAI.
    """
    disciplina: str = Field(
        default="Direito Civil",
        description="Disciplina jurídica para a questão"
    )
    tipo_questao: TipoQuestao = Field(
        default=TipoQuestao.PADRAO,
        description="Tipo da questão a ser gerada"
    )
    tipo_peca: Optional[TipoPeca] = Field(
        default=None,
        description="Tipo de peça processual (apenas para questões tipo PECA)"
    )
    numero_perguntas: int = Field(
        default=2,
        description="Número de perguntas a serem geradas"
    )
    environment: str = Field(
        default="prod",
        description="Ambiente de execução"
    )

class FlowOutput(BaseModel):
    """
    Output padronizado do Flow conforme documentação CrewAI.
    """
    questao_gerada: dict
    tempo_execucao: float
    status: str
    mensagem: str = ""
    arquivo_salvo: str = "" 