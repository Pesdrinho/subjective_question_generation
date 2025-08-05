"""
Modelos de dados para o sistema de geração de questões jurídicas.

Schemas Pydantic para todas as entidades do sistema.
"""

import time
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class TipoQuestao(str, Enum):
    """Tipos de questão jurídica disponíveis."""
    PADRAO = "padrao"
    PARECER = "parecer"
    PECA = "peca"


class TipoPeca(str, Enum):
    """Tipos específicos de peças processuais."""
    PETICAO_INICIAL = "peticao_inicial"
    CONTESTACAO = "contestacao"
    APELACAO = "apelacao"
    AGRAVO_INSTRUMENTO = "agravo_instrumento"
    RECURSO_ESPECIAL = "recurso_especial"
    RECURSO_EXTRAORDINARIO = "recurso_extraordinario"


class QuesitoCriterio(BaseModel):
    """Critérios de avaliação para um quesito específico."""
    conceito_0: str = Field(description="Conceito inadequado ou insuficiente")
    conceito_1: str = Field(description="Conceito limitado")
    conceito_2: str = Field(description="Conceito adequado")
    conceito_3: str = Field(description="Conceito bom")
    conceito_4: str = Field(description="Conceito excelente")


class QuesitosFixos(BaseModel):
    """Quesitos fixos aplicados a todas as questões - baseados nos arquivos YAML."""
    argumentacao: QuesitoCriterio = Field(description="Critérios de argumentação")
    raciocinio: QuesitoCriterio = Field(description="Critérios de raciocínio")
    comunicacao: QuesitoCriterio = Field(description="Critérios de comunicação")
    vernaculo: QuesitoCriterio = Field(description="Critérios de vernáculo")
    linguagem_juridica: QuesitoCriterio = Field(description="Critérios de linguagem jurídica")


class QuesitoPergunta(BaseModel):
    """Quesito específico variável com critérios de avaliação."""
    nome: str = Field(description="Nome/título do quesito")
    conceito_0: str = Field(description="Conceito inadequado ou insuficiente")
    conceito_1: str = Field(description="Conceito limitado")
    conceito_2: str = Field(description="Conceito adequado")
    conceito_3: str = Field(description="Conceito bom")
    conceito_4: str = Field(description="Conceito excelente")


class QuesitosVariaveisResponse(BaseModel):
    """
    Modelo para resposta estruturada de quesitos variáveis.
    Garante parsing consistente e validação de dados.
    """
    quesitos_variaveis: List[QuesitoPergunta] = Field(
        description="Lista de quesitos variáveis para avaliação"
    )

    def validate_count(self, expected_count: int) -> bool:
        """Valida se o número de quesitos está correto."""
        return len(self.quesitos_variaveis) == expected_count


class TopicoAvaliacao(BaseModel):
    """Tópico de avaliação para questões jurídicas."""
    nome: str = Field(description="Nome do tópico")
    descricao: str = Field(description="Descrição do tópico")
    peso: float = Field(default=1.0, description="Peso do tópico na avaliação")


class FlowInput(BaseModel):
    """Entrada para o fluxo de geração de questões."""
    disciplina: str = Field(description="Disciplina jurídica")
    tipo_questao: TipoQuestao = Field(description="Tipo da questão")
    tipo_peca: Optional[TipoPeca] = Field(None, description="Tipo específico de peça")


class FlowState(BaseModel):
    """Estado do fluxo LangGraph."""
    # Entrada
    disciplina: str
    tipo_questao: TipoQuestao
    tipo_peca: Optional[TipoPeca] = None
    
    # Metadados do fluxo
    execution_id: Optional[str] = None
    tempo_inicio: Optional[float] = None
    current_step: Optional[str] = None
    
    # Configuração carregada
    prompts: Optional[Dict[str, str]] = None
    quesitos_fixos_config: Optional[Dict[str, Any]] = None
    
    # Pesquisa contextual
    contexto_pesquisa: Optional[str] = None
    fontes_pesquisa: Optional[List[str]] = None
    
    # Conteúdo gerado
    texto_apoio: Optional[str] = None
    tipo_texto_apoio: Optional[str] = None
    perguntas: Optional[List[str]] = None
    padrao_resposta: Optional[str] = None
    quesitos_variaveis: Optional[List[dict]] = None
    
    # Resultado final
    questao_final: Optional["QuestaoJuridica"] = None
    
    class Config:
        arbitrary_types_allowed = True


class QuestionCrewOutput(BaseModel):
    """Output da crew de geração de questões."""
    disciplina: str
    texto_apoio: str
    tipo_texto_apoio: str
    perguntas: List[str]


class AnswerCrewOutput(BaseModel):
    """Output da crew de geração de respostas."""
    padrao_resposta: str


class QuestaoJuridica(BaseModel):
    """Questão jurídica completa formatada."""
    id_questao: str = Field(description="ID único da questão")
    disciplina: str = Field(description="Disciplina jurídica")
    tipo_questao: TipoQuestao = Field(description="Tipo da questão")
    tipo_peca: Optional[TipoPeca] = Field(None, description="Tipo específico de peça")
    
    # Conteúdo
    texto_apoio: str = Field(description="Texto de apoio/caso jurídico")
    tipo_texto_apoio: str = Field(description="Tipo do texto de apoio")
    perguntas: List[str] = Field(description="Lista de perguntas")
    padrao_resposta: str = Field(description="Padrão de resposta esperado")
    
    # Avaliação
    topicos_avaliacao: List[str] = Field(description="Tópicos de avaliação")
    quesitos_fixos: QuesitosFixos = Field(description="Quesitos fixos de avaliação")
    quesitos_especificos: List[QuesitoPergunta] = Field(description="Quesitos específicos")
    
    # Metadados
    tempo_geracao_segundos: float = Field(description="Tempo de geração em segundos")
    timestamp_criacao: int = Field(description="Timestamp de criação")
    
    class Config:
        use_enum_values = True


class FlowResult(BaseModel):
    """Resultado da execução do fluxo de geração de questões."""
    status: str = Field(description="Status da execução: success ou error")
    tempo_execucao: float = Field(description="Tempo de execução em segundos")
    
    # Sucesso
    questao_gerada: Optional[QuestaoJuridica] = Field(None, description="Questão gerada")
    arquivo_salvo: Optional[str] = Field(None, description="Caminho do arquivo salvo")
    
    # Erro
    error_message: Optional[str] = Field(None, description="Mensagem de erro")
    error_type: Optional[str] = Field(None, description="Tipo do erro")


def gerar_id_questao_deterministico(disciplina: str, tipo_questao: TipoQuestao, hash_content: str = None) -> str:
    """
    Gera um ID determinístico para questão jurídica.
    
    Args:
        disciplina: Nome da disciplina
        tipo_questao: Tipo da questão
        hash_content: Hash opcional para determinismo
        
    Returns:
        ID único da questão
    """
    import hashlib
    
    if not hash_content:
        hash_content = hashlib.md5(f"{disciplina}_{tipo_questao.value}_{time.time()}".encode()).hexdigest()[:12]
    
    timestamp = int(time.time())
    return f"questao_{tipo_questao.value}_{hash_content}_{timestamp}"


# Atualizar referências do modelo
FlowState.model_rebuild()