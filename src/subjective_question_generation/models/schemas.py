"""
Modelos de dados para o sistema de geração de questões jurídicas.

Schemas Pydantic para todas as entidades do sistema.
"""

import time
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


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
    """Critérios de avaliação para um quesito."""

    conceito_0: str = Field(description="Nível mais baixo")
    conceito_1: str = Field(description="Nível intermediário")
    conceito_2: str = Field(description="Nível médio")
    conceito_3: str = Field(description="Nível alto")
    conceito_4: str = Field(description="Nível excelente")


class QuesitoPergunta(BaseModel):
    """Pergunta/quesito individual para avaliação."""

    nome: str = Field(description="Nome do quesito")
    nao_aplica: Optional[str] = Field(None, description="Conceito quando não se aplica")
    conceito_0: str = Field(description="Conceito inadequado")
    conceito_1: str = Field(description="Conceito ruim")
    conceito_2: str = Field(description="Conceito intermediário")
    conceito_3: str = Field(description="Conceito bom")
    conceito_4: str = Field(description="Conceito excelente")


class QuesitosVariaveisResponse(BaseModel):
    """Modelo para resposta estruturada de quesitos variáveis."""

    quesitos_especificos: List[Dict[str, Any]] = Field(
        description="Lista de quesitos específicos com criterios"
    )

    def validate_count(self, expected_count: int) -> bool:
        """Valida se o número de quesitos está correto."""
        return len(self.quesitos_especificos) == expected_count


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

    model_config = ConfigDict(arbitrary_types_allowed=True)

    # Entrada
    disciplina: str
    tipo_questao: TipoQuestao
    tipo_peca: Optional[TipoPeca] = None

    # Metadados do fluxo
    execution_id: Optional[str] = None
    tempo_inicio: Optional[float] = None
    current_step: Optional[str] = None

    # Configuração carregada
    prompts: Optional[Dict[str, Any]] = None  # Agora armazena PromptTemplates
    quesitos_fixos_config: Optional[Dict[str, Any]] = None
    numero_perguntas: Optional[int] = None
    numero_quesitos_variaveis: Optional[int] = None

    # Pesquisa contextual
    contexto_pesquisa: Optional[str] = None
    fontes_pesquisa: Optional[List[str]] = None
    referencias_rag: Optional[List[Dict[str, Any]]] = None

    # Normas citadas no texto gerado, com o que se apurou sobre cada uma.
    #
    # O gatilho é o texto produzido, não a decisão de um agente: em execução
    # real do serviço oral, o agente chamou a ferramenta de legislação numa
    # geração e não chamou na seguinte. O requisito é sobre o texto.
    #
    # `situacao`/`revogado` nascem `None` — "não apurado" —, e só deixam de
    # ser quando o Senado entrar. `None` e `False` significam coisas
    # diferentes: o segundo é "apurado e está vigente".
    legislacao_consultada: List[Dict[str, Any]] = Field(default_factory=list)

    # As mesmas normas já renderizadas para o prompt (vigência + texto
    # consolidado). Guardado no estado, e não recalculado a cada etapa, para
    # que todos os nós que o consumirem vejam EXATAMENTE o mesmo material.
    contexto_legislacao: str = ""

    # ---------------------------------------------------- fontes oficiais
    # Consulta de jurisprudência formulada para esta geração.
    consulta_jurisprudencia: Optional[str] = None

    # Todo o material pesquisado JÁ RENDERIZADO para o prompt: todas as fontes
    # confiáveis do bundle, no mesmo nível, sem item principal.
    #
    # Guardado renderizado, e não recalculado por etapa, porque texto de apoio,
    # perguntas e padrão de resposta precisam ver EXATAMENTE o mesmo material.
    material_pesquisado: str = ""

    # Snapshot auditável criado ANTES da geração. O bundle completo NÃO viaja
    # aqui: ele é persistido uma vez no cache, e o estado carrega só a
    # identificação verificável. Ver flow/etapas/preparar_contexto.py.
    generation_context_id: Optional[str] = None
    generation_context_hash: Optional[str] = None
    context_ready: bool = False
    resumo_evidencia: Optional[Dict[str, Any]] = None

    # Degradação explícita: fonte -> motivo da falha.
    #
    # Existe para que "a fonte falhou" nunca se confunda com "a fonte não tinha
    # nada" nem com "a fonte respondeu". Um relatório que colapsa os três mente
    # sobre a saúde do sistema — foi o defeito que escondeu, no serviço oral,
    # que a pesquisa oficial simplesmente não estava sendo chamada.
    fontes_com_falha: Dict[str, str] = Field(default_factory=dict)

    # Veredicto dos gates de qualidade, em modo observação.
    #
    # Um dicionário só, e não três campos, porque os três pontos de plumbing
    # (declaração aqui, chave no `updates` do nó, entrada em
    # `get_step_requirements`) precisam ser mantidos em sincronia — e cada campo
    # novo é uma chance a mais de o LangGraph descartar a escrita em silêncio.
    #
    # Guarda o veredicto e a contagem, não o texto validado: o padrão de
    # resposta já está no estado, e duplicá-lo aqui infla o snapshot que o
    # `track_state` grava a cada nó.
    auditoria_validacao: Optional[Dict[str, Any]] = None

    # Conteúdo gerado
    texto_apoio: Optional[str] = None
    tipo_texto_apoio: Optional[str] = None
    perguntas: Optional[List[str]] = None
    padrao_resposta: Optional[str] = None
    quesitos_variaveis: Optional[List[dict]] = None

    # Explicação didática do espelho, ponto a ponto. Só peça e parecer; `None`
    # nas demais modalidades e quando a etapa está desligada.
    explicacao_espelho: Optional[str] = None

    # Resultado final
    questao_final: Optional["QuestaoJuridica"] = None

    @property
    def dispositivos_revogados(self) -> List[str]:
        """
        Dispositivos citados que a apuração marcou como revogados.

        Só a revogação **total** do artigo conta: revogar um inciso ou um
        parágrafo não invalida o caput. O art. 8º da Lei 8.112/1990 tem o
        inciso III revogado e o caput em pleno vigor — tratar os dois casos
        como um só faria o gate reprovar toda questão que cite o artigo, e
        reprovação errada é pior que ausência de gate.
        """
        return [
            f"{d.get('norma')} art. {d.get('artigo')}"
            for d in self.legislacao_consultada
            if d.get("revogado")
        ]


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

    model_config = ConfigDict(use_enum_values=True)

    id_questao: str = Field(description="ID único da questão")
    disciplina: str = Field(description="Disciplina jurídica")
    tipo_questao: TipoQuestao = Field(description="Tipo da questão")
    tipo_peca: Optional[TipoPeca] = Field(None, description="Tipo específico de peça")

    # Conteúdo
    texto_apoio: str = Field(description="Texto de apoio/caso jurídico")
    tipo_texto_apoio: str = Field(description="Tipo do texto de apoio")
    perguntas: List[str] = Field(description="Lista de perguntas")
    padrao_resposta: str = Field(description="Padrão de resposta esperado")
    explicacao_espelho: Optional[str] = Field(
        default=None,
        description=(
            "Explicação ponto a ponto do espelho (texto puro), com fundamento legal "
            "verificado. Só para peça e parecer."
        ),
    )

    # Avaliação
    topicos_avaliacao: List[str] = Field(description="Tópicos de avaliação")
    quesitos_fixos: List[QuesitoPergunta] = Field(
        description="Quesitos fixos de avaliação"
    )
    quesitos_especificos: List[QuesitoPergunta] = Field(
        description="Quesitos específicos"
    )

    # Referências RAG (observabilidade)
    referencias_rag: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description="Lista de referências RAG usadas na geração (documentos, scores, fontes)",
    )

    # Rastro das fontes jurídicas oficiais.
    #
    # Campo SEPARADO de `referencias_rag`, e não uma extensão dele: aquele
    # modelo valida `score_similaridade` em [0, 1], e fonte oficial não produz
    # score de similaridade. Sobrecarregá-lo levantaria no último nó, depois de
    # toda chamada de LLM já paga.
    #
    # Guarda a identificação verificável, não o texto: o inteiro teor já está
    # no bundle, e duplicá-lo aqui infla a saída sem acrescentar
    # rastreabilidade. É o bloco que permite responder, meses depois, "de onde
    # veio esta afirmação?".
    evidencias_auditoria: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Auditoria das fontes jurídicas oficiais consultadas",
    )

    # Metadados
    tempo_geracao_segundos: float = Field(description="Tempo de geração em segundos")
    timestamp_criacao: int = Field(description="Timestamp de criação")


class FlowResult(BaseModel):
    """Resultado da execução do fluxo de geração de questões."""

    status: str = Field(description="Status da execução: success ou error")
    tempo_execucao: float = Field(description="Tempo de execução em segundos")

    # Sucesso
    questao_gerada: Optional[QuestaoJuridica] = Field(
        None, description="Questão gerada"
    )
    arquivo_salvo: Optional[str] = Field(None, description="Caminho do arquivo salvo")

    # Preenchido também no caminho de erro: uma geração que falhou no meio já
    # consumiu token, e esconder isso subestima o custo real do lote.
    uso_tokens: Optional[Dict[str, Any]] = Field(
        None, description="Consumo de tokens da execução, por etapa"
    )

    # Erro
    error_message: Optional[str] = Field(None, description="Mensagem de erro")
    error_type: Optional[str] = Field(None, description="Tipo do erro")


def gerar_id_questao_deterministico(
    disciplina: str, tipo_questao: TipoQuestao, hash_content: str | None = None
) -> str:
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
        hash_content = hashlib.md5(
            f"{disciplina}_{tipo_questao.value}_{time.time()}".encode()
        ).hexdigest()[:12]

    timestamp = int(time.time())
    return f"questao_{tipo_questao.value}_{hash_content}_{timestamp}"


# Atualizar referências do modelo
FlowState.model_rebuild()
