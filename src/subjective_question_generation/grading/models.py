"""
Contrato de dados da correção de respostas.

A correção compara a resposta do aluno com o espelho que a geração produziu
(`padrao_resposta` + quesitos) e devolve, por quesito, um conceito e os
apontamentos que o sustentam.

Três decisões de desenho estão codificadas aqui, e não só no prompt:

1. **Conceito por quesito, nota por aritmética.** O modelo atribui um conceito
   a cada quesito; a nota final é calculada por código (`aggregation.py`).
   Pedir a nota ao modelo cria uma segunda opinião que contradiz os conceitos
   que ele mesmo acabou de dar (docs/tranferencia-subjetivas/05 §3).

2. **Apontamento sem trecho literal não é apontamento.** Todo apontamento
   referencia a linha da resposta, o trecho do aluno e o trecho do espelho. O
   trecho do aluno é conferido por código contra o texto numerado
   (`trecho_verificado`) — citação inventada pelo corretor é a mesma falha que
   a geração combate nas citações jurídicas.

3. **Quesito que falhou não derruba a correção.** Depois das tentativas, ele vira
   `situacao="falhou"` com o motivo, e sai do numerador e do denominador.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

# --------------------------------------------------------------------------- #
#                         Resposta do aluno, já extraída                       #
# --------------------------------------------------------------------------- #


class FormatoArquivo(str, Enum):
    TXT = "txt"
    PDF = "pdf"
    DOCX = "docx"
    TEXTO = "texto"  # enviado como campo de formulário, sem arquivo


class RespostaExtraida(BaseModel):
    """Texto da resposta do aluno pronto para correção."""

    texto: str = Field(description="Texto normalizado (quebras de linha preservadas)")
    texto_numerado: str = Field(
        description="Mesmo texto com prefixo 'L001| ' por linha — é o que o corretor lê"
    )
    linhas: list[str] = Field(description="Linhas do texto, índice 0 = linha 1")
    formato: FormatoArquivo
    nome_arquivo: str | None = None
    total_linhas: int = Field(description="Linhas não vazias")
    total_paragrafos: int
    total_palavras: int
    avisos: list[str] = Field(
        default_factory=list,
        description="Ex.: PDF com pouco texto extraível (provável digitalização)",
    )


# --------------------------------------------------------------------------- #
#                                Quesito a corrigir                            #
# --------------------------------------------------------------------------- #


class OrigemQuesito(str, Enum):
    FIXO = "fixo"  # rubrica formal, igual para toda questão da modalidade
    ESPECIFICO = "especifico"  # rubrica de conteúdo, gerada com a questão


class QuesitoRubrica(BaseModel):
    """Um quesito do espelho, normalizado para o corretor."""

    id: str = Field(description="Identificador estável: 'F01', 'E03'")
    nome: str
    origem: OrigemQuesito
    descritores: dict[int, str] = Field(
        description="Conceito → descritor. Só os conceitos com descritor não vazio"
    )
    nao_aplica: str | None = None
    conceito_maximo: int = Field(description="Maior chave de `descritores` (1 nos binários, 4 nos demais)")
    peso: float = 1.0
    avaliavel_em_texto: bool = Field(
        default=True,
        description="False para o que não se mede num texto digitado (ex.: margens)",
    )

    @property
    def binario(self) -> bool:
        return self.conceito_maximo == 1


# --------------------------------------------------------------------------- #
#                         Apontamento e avaliação de quesito                   #
# --------------------------------------------------------------------------- #


class Gravidade(str, Enum):
    CRITICA = "critica"  # erro jurídico ou omissão que derruba o quesito
    RELEVANTE = "relevante"  # imprecisão que custa conceito
    MENOR = "menor"  # forma, redação, detalhe


class TipoApontamento(str, Enum):
    OMISSAO = "omissao"  # o espelho exige e a resposta não traz
    ERRO_JURIDICO = "erro_juridico"  # tese, instituto ou conclusão errada
    FUNDAMENTACAO_INCORRETA = "fundamentacao_incorreta"  # dispositivo/precedente errado ou inexistente
    FUNDAMENTACAO_AUSENTE = "fundamentacao_ausente"  # conclusão sem base legal/jurisprudencial
    IMPRECISAO = "imprecisao"
    ESTRUTURA = "estrutura"  # bloco obrigatório da peça/parecer ausente ou fora de ordem
    FATO_INVENTADO = "fato_inventado"  # afirma fato que não está no texto de apoio
    CITACAO_SEM_APLICACAO = "citacao_sem_aplicacao"  # cita sem aplicar ao caso
    FORMA = "forma"  # linguagem, coesão, paragrafação
    ACERTO = "acerto"  # ponto forte — registrado para o feedback


class Apontamento(BaseModel):
    """Uma inconsistência (ou acerto) localizada na resposta."""

    tipo: TipoApontamento
    gravidade: Gravidade
    linhas: list[int] = Field(
        default_factory=list,
        description="Linhas da resposta (1-based). Vazio quando o problema é omissão",
    )
    trecho_resposta: str | None = Field(
        None, description="Citação literal da resposta; None em omissão"
    )
    trecho_espelho: str | None = Field(
        None, description="Trecho do padrão de resposta que o ponto confronta"
    )
    descricao: str = Field(description="O que está errado ou faltando, e por quê")
    como_corrigir: str = Field(description="O que o aluno deveria ter escrito")
    trecho_verificado: bool | None = Field(
        None,
        description="Preenchido por código: o trecho_resposta existe de fato no texto?",
    )


class SituacaoQuesito(str, Enum):
    AVALIADO = "avaliado"
    NAO_APLICA = "nao_aplica"
    NAO_AVALIAVEL = "nao_avaliavel"  # ex.: margens em texto digitado
    FALHOU = "falhou"  # LLM falhou após as tentativas


class AvaliacaoQuesito(BaseModel):
    """Resultado da correção de um quesito."""

    id: str
    nome: str
    origem: OrigemQuesito
    situacao: SituacaoQuesito
    conceito: int | None = None
    conceito_maximo: int
    peso: float = 1.0
    descritor_atribuido: str | None = None
    justificativa: str = ""
    elementos_esperados: list[ElementoEsperado] = Field(default_factory=list)
    apontamentos: list[Apontamento] = Field(default_factory=list)
    confianca: Literal["alta", "media", "baixa"] = "media"
    motivo_falha: str | None = None

    @property
    def conta_na_nota(self) -> bool:
        return self.situacao == SituacaoQuesito.AVALIADO and self.conceito is not None


class ElementoEsperado(BaseModel):
    """Um elemento que o descritor/espelho exige, e se a resposta o traz."""

    elemento: str
    status: Literal["presente", "parcial", "ausente", "incorreto"]
    linhas: list[int] = Field(default_factory=list)
    evidencia: str | None = Field(None, description="Trecho literal da resposta")


AvaliacaoQuesito.model_rebuild()


# --------------------------------------------------------------------------- #
#                     Saída estruturada pedida ao LLM, por quesito             #
# --------------------------------------------------------------------------- #


class SaidaLLMQuesito(BaseModel):
    """
    O que o modelo devolve para UM quesito.

    A ordem dos campos é deliberada: os elementos e a justificativa vêm antes do
    conceito, para que o conceito seja consequência da análise e não o
    contrário.
    """

    model_config = ConfigDict(extra="ignore")

    elementos_esperados: list[ElementoEsperado] = Field(default_factory=list)
    justificativa: str
    apontamentos: list[Apontamento] = Field(default_factory=list)
    nao_aplica: bool = False
    conceito: int | None = None
    confianca: Literal["alta", "media", "baixa"] = "media"


class ItemChecklist(SaidaLLMQuesito):
    """Um quesito estrutural dentro do checklist em lote."""

    id: str


class SaidaLLMChecklist(BaseModel):
    """
    Quesitos fixos (estruturais) avaliados numa chamada só.

    Exceção consciente à regra "um quesito por chamada": os fixos de parecer e
    peça são binários de presença (endereçamento, qualificação, pedidos...), e
    é no juízo graduado 0–4 que o modelo nivela os critérios entre si. Avaliar
    17 presenças em 17 chamadas multiplica custo e exposição a erro transitório
    sem ganho medido.
    """

    model_config = ConfigDict(extra="ignore")

    peca_identificada: str | None = Field(
        None, description="Peça/modalidade que a resposta efetivamente redigiu"
    )
    peca_adequada: bool | None = Field(
        None, description="A resposta redigiu a peça/modalidade pedida?"
    )
    observacao_estrutura: str | None = None
    itens: list[ItemChecklist] = Field(default_factory=list)


class SaidaLLMFeedback(BaseModel):
    """Síntese redigida DEPOIS dos conceitos fixados — nunca antes."""

    model_config = ConfigDict(extra="ignore")

    resumo_geral: str
    principais_erros: list[str] = Field(default_factory=list)
    pontos_fortes: list[str] = Field(default_factory=list)
    recomendacoes_estudo: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
#                              Sinalizações transversais                       #
# --------------------------------------------------------------------------- #


class Sinalizacao(BaseModel):
    """
    Achado que não é conceito de quesito: citação revogada, resposta evasiva,
    peça possivelmente inadequada. Vira aviso, nunca desconto automático — quem
    decide o peso é a banca (doc 05 §3, `verificar_citacoes_aluno`).
    """

    codigo: str = Field(description="Ex.: 'dispositivo_revogado', 'resposta_evasiva'")
    severidade: Literal["alta", "media", "baixa"]
    detalhe: str
    linhas: list[int] = Field(default_factory=list)
    trecho: str | None = None


class CitacaoAluno(BaseModel):
    """Citação jurídica encontrada na resposta do aluno."""

    tipo: str
    texto: str
    linha: int | None = None
    presente_no_espelho: bool = False
    vigencia: str | None = Field(None, description="Situação apurada no Senado, quando consultada")
    revogado: bool | None = None


# --------------------------------------------------------------------------- #
#                                  Resultado final                             #
# --------------------------------------------------------------------------- #


class NotaCorrecao(BaseModel):
    nota_final: float
    nota_maxima: float
    percentual: float
    nota_conteudo: float | None = Field(None, description="Só quesitos específicos, na mesma escala")
    nota_forma: float | None = Field(None, description="Só quesitos fixos, na mesma escala")
    quesitos_considerados: int
    quesitos_excluidos: int
    observacao: str = (
        "Nota calculada por código a partir dos conceitos. Régua ainda não "
        "calibrada contra corretor humano — use como orientação."
    )


class ResultadoCorrecao(BaseModel):
    """Resposta completa da rota de correção."""

    id_correcao: str
    id_questao: str
    status: Literal["success", "partial", "error"]
    origem_questao: Literal["repositorio", "payload"]
    disciplina: str
    tipo_questao: str
    tipo_peca: str | None = None

    nota: NotaCorrecao | None = None
    quesitos: list[AvaliacaoQuesito] = Field(default_factory=list)

    resumo_geral: str = ""
    principais_erros: list[str] = Field(
        default_factory=list, description="Os erros que mais custaram, em ordem"
    )
    pontos_fortes: list[str] = Field(default_factory=list)
    recomendacoes_estudo: list[str] = Field(default_factory=list)

    sinalizacoes: list[Sinalizacao] = Field(default_factory=list)
    citacoes_aluno: list[CitacaoAluno] = Field(default_factory=list)

    resposta: dict[str, Any] = Field(
        default_factory=dict,
        description="Metadados da resposta: formato, linhas, palavras, avisos",
    )
    metadados: dict[str, Any] = Field(
        default_factory=dict,
        description="Modelo, tempo, tokens, versão da rubrica",
    )
    mensagem: str = ""
