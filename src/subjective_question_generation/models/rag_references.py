"""
Modelos para referências RAG (Retrieval Augmented Generation).

Classes Pydantic para rastrear e auditar todos os documentos recuperados
pelo RAG do Supabase durante a geração de questões jurídicas.

Projetado para observabilidade e auditoria:
- Identifica exatamente quais documentos foram consultados
- Preserva trechos retornados e scores de similaridade
- Registra queries executadas para rastreabilidade completa
"""

# Imports padrão
from typing import Any, Dict, List, Optional

# Imports de terceiros
from pydantic import BaseModel, Field


def _limpar_referencia(bruto: Any) -> Optional[str]:
    """
    Remove o negrito markdown com que a ingestão gravou a referência.

    O acervo traz `**Constituição Federal de 1988 (Direito de Reunião)**`; os
    asteriscos atrapalham a comparação por substring dos validadores.
    """
    texto = str(bruto or "").strip().strip("*").strip()
    return texto or None


class ReferenciaRAG(BaseModel):
    """
    Referência individual recuperada pelo RAG do Supabase.

    Modelo projetado para auditoria: permite rastrear exatamente
    quais documentos foram consultados, que trecho foi retornado,
    e com qual score de relevância durante a geração da questão.

    Campos descritivos para o auditor:
    - documento_nome: identifica o material consultado
    - documento_fonte: caminho/URL para localização do arquivo original
    - tipo_documento: classifica a natureza jurídica (lei, jurisprudência, doutrina)
    - conteudo_recuperado: trecho efetivamente retornado pelo RAG
    - score_similaridade: indica a relevância do resultado
    - query_utilizada: mostra a consulta que originou o resultado
    - metadados: dados brutos adicionais do Supabase para rastreabilidade completa
    """
    documento_nome: str = Field(
        description="Nome do documento recuperado (ex: 'CF_1988_Titulo_II.pdf')"
    )
    documento_fonte: str = Field(
        description="Caminho ou URL do arquivo original no Supabase"
    )
    tipo_documento: str = Field(
        description="Tipo do documento: 'lei', 'jurisprudencia', 'doutrina', etc."
    )
    conteudo_recuperado: str = Field(
        description="Trecho do conteúdo efetivamente retornado pelo RAG"
    )
    score_similaridade: float = Field(
        description="Score de similaridade vetorial (0.0 a 1.0)",
        ge=0.0,
        le=1.0
    )
    query_utilizada: str = Field(
        description="Query de busca que originou este resultado"
    )
    metadados: Dict[str, Any] = Field(
        default_factory=dict,
        description="Metadados brutos retornados pelo Supabase para rastreabilidade"
    )

    # Campos opcionais de metadata expandida
    artigo: Optional[str] = Field(
        default=None,
        description="Artigo específico referenciado no documento (ex: 'Art. 5º')"
    )
    tribunal: Optional[str] = Field(
        default=None,
        description="Tribunal de origem, se jurisprudência (ex: 'STF', 'STJ')"
    )
    area_juridica: Optional[str] = Field(
        default=None,
        description="Área jurídica do documento (ex: 'Direito Civil')"
    )
    disciplina: Optional[str] = Field(
        default=None,
        description="Disciplina associada ao documento"
    )

    # Identidade GRANULAR do chunk, distinta do arquivo que o contém.
    #
    # A ingestão grava `metadata.referencia` — "Constituição Federal de 1988
    # (Direito de Reunião)" — enquanto `document_name` é o relatório inteiro
    # ("Relatório de Extração Direito Constitucional (Infos 1003-1007)").
    #
    # É a precedência do doc 07 §4: *um nome amplo de relatório é contêiner,
    # não identidade do chunk*. Ele reúne doutrina, norma e jurisprudência ao
    # mesmo tempo, então ancorar pelo arquivo deixaria passar precedente sem
    # relação. Os validadores comparam por `titulo_caso`; sem ele, dois chunks
    # do mesmo relatório pareceriam o mesmo documento-âncora e a checagem de
    # mistura de julgados nunca dispararia.
    titulo_caso: Optional[str] = Field(
        default=None,
        description="Identidade granular do chunk (o caso ou a norma)"
    )
    referencia_caso: Optional[str] = Field(
        default=None,
        description="Referência processual/normativa, quando destacada"
    )


class ReferenciasRAGCollection(BaseModel):
    """
    Coleção de todas as referências RAG usadas na geração de uma questão.

    Agrega informações de observabilidade sobre todas as consultas
    RAG realizadas durante o fluxo de geração, permitindo:
    - Auditoria completa dos documentos consultados
    - Verificação de quais fontes efetivamente influenciaram a resposta
    - Rastreamento de todas as queries executadas
    """
    referencias: List[ReferenciaRAG] = Field(
        default_factory=list,
        description="Lista de todas as referências individuais recuperadas"
    )
    total_consultas_realizadas: int = Field(
        default=0,
        description="Número total de consultas RAG executadas"
    )
    total_documentos_recuperados: int = Field(
        default=0,
        description="Número total de documentos recuperados em todas as consultas"
    )
    consultas_realizadas: List[str] = Field(
        default_factory=list,
        description="Lista de todas as queries RAG executadas"
    )

    def adicionar_resultados(
        self,
        query: str,
        resultados_brutos: List[Dict[str, Any]]
    ) -> None:
        """
        Adiciona resultados de uma consulta RAG à coleção.

        Args:
            query: Query de busca executada
            resultados_brutos: Lista de dicts com resultados brutos do Supabase
        """
        self.consultas_realizadas.append(query)
        self.total_consultas_realizadas += 1

        for resultado in resultados_brutos:
            metadata = resultado.get("metadata", {}) or {}

            referencia = ReferenciaRAG(
                documento_nome=metadata.get("document_name", metadata.get("title", "Documento não identificado")),
                documento_fonte=metadata.get("source", metadata.get("file_path", "Fonte não identificada")),
                tipo_documento=metadata.get("tipo", metadata.get("type", "documento")),
                conteudo_recuperado=resultado.get("content", ""),
                score_similaridade=resultado.get("similarity", 0.0),
                query_utilizada=query,
                metadados=metadata,
                artigo=metadata.get("artigo"),
                tribunal=metadata.get("tribunal"),
                area_juridica=metadata.get("area"),
                disciplina=metadata.get("disciplina"),
                # Precedência: identidade explícita e granular primeiro; o nome
                # do relatório é o último recurso, não a primeira escolha.
                titulo_caso=_limpar_referencia(
                    metadata.get("titulo_caso") or metadata.get("referencia")
                ),
                referencia_caso=_limpar_referencia(metadata.get("referencia")),
            )
            self.referencias.append(referencia)
            self.total_documentos_recuperados += 1

    def resumo_auditoria(self) -> str:
        """
        Retorna um resumo textual das referências para log/debug.
        """
        if not self.referencias:
            return "Nenhuma referência RAG capturada."

        linhas = [
            f"📚 RAG: {self.total_documentos_recuperados} documento(s) em "
            f"{self.total_consultas_realizadas} consulta(s)",
            ""
        ]
        for i, ref in enumerate(self.referencias, 1):
            linhas.append(
                f"  {i}. [{ref.tipo_documento.upper()}] {ref.documento_nome} "
                f"(score: {ref.score_similaridade:.1%}) — query: '{ref.query_utilizada[:50]}...'"
            )

        return "\n".join(linhas)
