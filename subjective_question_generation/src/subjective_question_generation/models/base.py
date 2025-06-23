"""
Modelos base fundamentais para o sistema de geração de questões jurídicas.

Este módulo contém os modelos Pydantic que representam as estruturas básicas
do sistema, incluindo quesitos de avaliação e elementos fundamentais.
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class TipoQuestao(str, Enum):
    """Define os tipos de questões subjetivas que podem ser geradas."""
    PADRAO = "padrao"
    PARECER = "parecer"
    PECA = "peca"

class TipoPeca(str, Enum):
    """Define os tipos de peças processuais que podem ser geradas."""
    CONTESTACAO = "contestacao"
    APELACAO = "apelacao"
    AGRAVO_DE_INSTRUMENTO = "agravo_de_instrumento"
    RECURSO_ESPECIAL = "recurso_especial"
    RECURSO_EXTRAORDINARIO = "recurso_extraordinario"
    PETICAO_INICIAL = "peticao_inicial"

class QuesitoCriterio(BaseModel):
    """
    Modelo para representar um quesito de critério de correção.
    
    Define os diferentes níveis de conceito (0-4) para avaliação
    de aspectos específicos das respostas dos candidatos.
    """
    conceito_0: str = Field(
        description="Descrição do conceito 0 do quesito (nível mais baixo)"
    )
    conceito_1: str = Field(
        description="Descrição do conceito 1 do quesito"
    )
    conceito_2: str = Field(
        description="Descrição do conceito 2 do quesito"
    )
    conceito_3: Optional[str] = Field(
        description="Descrição do conceito 3 do quesito, se aplicável",
        default=None
    )
    conceito_4: Optional[str] = Field(
        description="Descrição do conceito 4 do quesito (nível mais alto), se aplicável",
        default=None
    )

class QuesitosFixos(BaseModel):
    """
    Modelo para representar os quesitos fixos de correção.
    
    Estes quesitos são aplicados a todas as questões, independente
    do conteúdo específico abordado.
    """
    argumentacao: QuesitoCriterio = Field(
        description="Critérios para avaliação da capacidade de argumentação"
    )
    raciocinio: QuesitoCriterio = Field(
        description="Critérios para avaliação da articulação do raciocínio"
    )
    comunicacao: QuesitoCriterio = Field(
        description="Critérios para avaliação da capacidade de comunicação oral"
    )
    vernaculo: QuesitoCriterio = Field(
        description="Critérios para avaliação do uso correto do vernáculo"
    )
    linguagem_juridica: QuesitoCriterio = Field(
        description="Critérios para avaliação da precisão da linguagem jurídica"
    )

class QuesitoPergunta(BaseModel):
    """
    Modelo para representar um quesito específico de uma pergunta.
    
    Cada pergunta da questão pode ter critérios específicos de avaliação
    além dos quesitos fixos.
    """
    quesito_variavel: str = Field(
        description="Avaliação da coerência com a pergunta específica que gerou este quesito"
    )
    criterios: QuesitoCriterio = Field(
        description="Critérios de avaliação para esta pergunta específica"
    )

class PerguntaComResposta(BaseModel):
    """
    Modelo para representar uma pergunta e seu padrão de resposta.
    
    Une a pergunta formulada com a resposta esperada,
    facilitando a criação de padrões de correção.
    """
    pergunta: str = Field(
        description="Texto da pergunta"
    )
    padrao_resposta: str = Field(
        description="Padrão de resposta explicativo, detalhando todo o conhecimento necessário para responder."
    )
    sugestao_resposta: str = Field(
        description="Sugestão de texto final que o candidato escreveria, aplicando o conhecimento do padrão de resposta."
    )

class ReferenciaLegal(BaseModel):
    """
    Modelo para representar uma referência legal citada.
    
    Padroniza como são armazenadas as referências a dispositivos legais,
    jurisprudência e doutrina.
    """
    tipo: str = Field(
        description="Tipo da referência (lei, decreto, súmula, etc.)"
    )
    numero: str = Field(
        description="Número do dispositivo legal"
    )
    ano: Optional[str] = Field(
        description="Ano do dispositivo, se aplicável",
        default=None
    )
    artigo: Optional[str] = Field(
        description="Artigo específico citado, se aplicável",
        default=None
    )
    descricao: str = Field(
        description="Descrição ou ementa do dispositivo"
    )
    url: Optional[str] = Field(
        description="URL para consulta do dispositivo, se disponível",
        default=None
    )

class TopicoAvaliacao(BaseModel):
    """
    Modelo para representar um tópico de avaliação.
    
    Organiza os tópicos e subtópicos que serão abordados
    na questão de forma estruturada.
    """
    topico_principal: str = Field(
        description="Nome do tópico principal"
    )
    subtopicos: List[str] = Field(
        description="Lista de subtópicos relacionados",
        default_factory=list
    )
    relevancia: Optional[str] = Field(
        description="Nível de relevância do tópico (alta, média, baixa)",
        default="média"
    ) 