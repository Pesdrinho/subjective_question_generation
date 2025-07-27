"""
Modelo de saída final do sistema - QuestaoJuridica.

Este módulo contém o modelo que representa o produto final
do sistema: uma questão jurídica completa e estruturada.
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import hashlib

from .base import (
    QuesitosFixos, 
    QuesitoPergunta, 
    TopicoAvaliacao,
    TipoQuestao,
    TipoPeca
)

def gerar_id_questao_deterministico(disciplina: str, tipo_questao: str, timestamp: str = None) -> str:
    """
    Gera um ID determinístico para a questão baseado na disciplina e tipo.
    
    Args:
        disciplina: Nome da disciplina jurídica
        tipo_questao: Tipo da questão (padrao, parecer, peca)
        timestamp: Timestamp opcional para unicidade
        
    Returns:
        ID determinístico no formato Q-{hash8}-{tipo}-{ano}
    """
    if timestamp is None:
        timestamp = datetime.now().strftime("%Y%m%d%H%M")
    
    # Criar string base para hash
    base_string = f"{disciplina.lower().strip()}_{tipo_questao}_{timestamp}"
    
    # Gerar hash MD5 e pegar primeiros 8 caracteres
    hash_object = hashlib.md5(base_string.encode())
    hash_hex = hash_object.hexdigest()[:8].upper()
    
    # Formato: Q-{hash8}-{tipo_abrev}-{ano}
    tipo_abrev = {
        "padrao": "PAD",
        "parecer": "PAR", 
        "peca": "PEC"
    }.get(tipo_questao.lower(), "PAD")
    
    ano = datetime.now().year
    
    return f"Q-{hash_hex}-{tipo_abrev}-{ano}"

class QuestaoJuridica(BaseModel):
    """
    Modelo completo para representar uma questão jurídica de concurso.
    
    Este é o produto final do sistema, contendo todos os elementos
    necessários para uma questão de prova oral de concurso jurídico.
    """
    # Identificação e contexto
    id_questao: str = Field(
        description="ID único da questão gerada (formato determinístico)"
    )
    id_materia: str = Field(
        description="ID da matéria jurídica abordada na questão"
    )
    disciplina: str = Field(
        description="A disciplina jurídica abordada na questão"
    )
    tipo_questao: TipoQuestao = Field(
        description="Tipo de questão (PADRAO, PARECER ou PECA)"
    )
    tipo_peca: Optional[TipoPeca] = Field(
        description="Tipo específico de peça processual, se aplicável",
        default=None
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
    
    # Padrão de resposta único e integrado
    padrao_resposta: str = Field(
        description="Padrão de resposta completo que integra todas as perguntas da questão"
    )
    
    # Avaliação e tópicos
    topicos_avaliacao: List[TopicoAvaliacao] = Field(
        description="Tópicos e subtópicos abordados na questão de forma estruturada",
        default_factory=list
    )
    
    # Quesitos de avaliação
    quesitos_fixos: QuesitosFixos = Field(
        description="Quesitos fixos de avaliação aplicados a todas as questões"
    )
    quesitos_especificos: List[QuesitoPergunta] = Field(
        description="Quesitos específicos para cada pergunta da questão",
        default_factory=list
    )
    
    # Metadados de geração
    data_geracao: datetime = Field(
        description="Data e hora de geração da questão",
        default_factory=datetime.now
    )
    versao_sistema: str = Field(
        description="Versão do sistema que gerou a questão",
        default="1.0.0"
    )
    tempo_geracao: Optional[float] = Field(
        description="Tempo total de geração em segundos",
        default=None
    )
    tokens_utilizados: Optional[int] = Field(
        description="Total de tokens utilizados na geração",
        default=None
    )
    
    # Validação estrutural simplificada
    validacao_estrutural: bool = Field(
        description="Indica se a questão passou na validação estrutural",
        default=False
    )
    
    class Config:
        """Configuração do modelo Pydantic."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    @classmethod
    def criar_com_id_deterministico(
        cls, 
        disciplina: str, 
        tipo_questao: TipoQuestao,
        **kwargs
    ) -> "QuestaoJuridica":
        """
        Factory method para criar questão com ID determinístico.
        
        Args:
            disciplina: Nome da disciplina
            tipo_questao: Tipo da questão
            **kwargs: Outros parâmetros do modelo
            
        Returns:
            Instância de QuestaoJuridica com ID determinístico
        """
        id_questao = gerar_id_questao_deterministico(
            disciplina=disciplina,
            tipo_questao=tipo_questao.value
        )
        
        return cls(
            id_questao=id_questao,
            disciplina=disciplina,
            tipo_questao=tipo_questao,
            **kwargs
        )
        
    def to_dict_for_export(self) -> Dict:
        """
        Converte a questão para um dicionário otimizado para exportação.
        
        Remove metadados internos e organiza os dados para apresentação.
        """
        return {
            "identificacao": {
                "id_questao": self.id_questao,
                "disciplina": self.disciplina,
                "id_materia": self.id_materia,
                "tipo_questao": self.tipo_questao.value,
                "tipo_peca": self.tipo_peca.value if self.tipo_peca else None,
                "data_geracao": self.data_geracao.isoformat()
            },
            "conteudo": {
                "texto_apoio": self.texto_apoio,
                "tipo_texto_apoio": self.tipo_texto_apoio,
                "perguntas": self.perguntas,
                "padrao_resposta": self.padrao_resposta
            },
            "avaliacao": {
                "topicos_avaliacao": [t.model_dump() for t in self.topicos_avaliacao],
                "quesitos_fixos": self.quesitos_fixos.model_dump(),
                "quesitos_especificos": [q.model_dump() for q in self.quesitos_especificos]
            },
            "metadados": {
                "validacao_estrutural": self.validacao_estrutural,
                "tempo_geracao": self.tempo_geracao,
                "tokens_utilizados": self.tokens_utilizados,
                "versao_sistema": self.versao_sistema
            }
        }
    
    def get_summary(self) -> str:
        """
        Retorna um resumo textual da questão.
        """
        return f"""
Questão {self.id_questao} - {self.disciplina}
Tipo: {self.tipo_questao.value}
Perguntas: {len(self.perguntas)}
Validação: {'✓' if self.validacao_estrutural else '✗'}
        """.strip() 