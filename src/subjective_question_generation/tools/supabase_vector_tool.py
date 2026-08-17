"""
Ferramenta de busca vetorial com Supabase para documentos jurídicos.

VERSÃO STANDALONE - Não depende do LangChain para evitar incompatibilidades
com Pydantic V1 no Python 3.14.

Permite busca semântica em bases de conhecimento jurídico via Supabase pgvector.
"""

import os
from typing import Dict, List, Optional

# ============================================================================
# CONFIGURAÇÃO GLOBAL DO MÓDULO
# ============================================================================

# Modelo de embedding — contrato com a base vetorial, não preferência.
#
# A RPC `match_legal_documents` lê a tabela `documents`, construída pelo
# `oral_question_generation` com **text-embedding-3-small** em 1.536 dimensões
# nativas (o ADR-5 daquele repositório). Este serviço vinha consultando com
# `text-embedding-3-large` truncado em 1.536: mesma dimensionalidade, espaço
# vetorial diferente.
#
# Medido em 17/08/2026, embutindo um documento com o próprio conteúdo:
#
#   text-embedding-3-small          auto-similaridade 1,0000  ✅ encontra-se
#   text-embedding-3-large (1536)   auto-similaridade 0,0486  ❌ não se encontra
#
# Como 0,0486 fica abaixo de MIN_SIMILARITY_THRESHOLD, **toda** busca vetorial
# devolvia zero — o RAG não contribuía nada, em silêncio.
#
# Trocar este modelo sem revetorizar a base repete exatamente esse defeito.
DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"

DEFAULT_MATCH_COUNT = 5
MIN_SIMILARITY_THRESHOLD = 0.10

# Todo acesso a modelo passa pelo OpenRouter — inclusive embeddings, que ele
# expõe em /embeddings com contrato compatível com o da OpenAI.
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# Dimensionalidade. Nativa do text-embedding-3-small, então não é preciso
# passar `dimensions` na chamada — e não se deve: truncar cria outro espaço.
EMBEDDING_DIMENSIONS = int(os.getenv("EMBEDDING_DIMENSIONS", "1536"))

# Há duas tabelas no mesmo Supabase, e a RPC lê a primeira:
#
#   documents        2166 linhas · text-embedding-3-small · 12 disciplinas
#                    corpus do oral_question_generation (o `source` do metadata
#                    aponta para o repositório dele). É o que a busca usa.
#   legal_documents   893 linhas · text-embedding-3-large 3072 · 5 disciplinas
#                    gerado por scripts/vectorize_legal_docs.py a partir de
#                    docs/*.md. Não é consultado hoje, por decisão de
#                    17/08/2026: `documents` está mais atualizado e cobre mais
#                    matérias.
SUPABASE_RPC_FUNCTION = os.getenv("SUPABASE_RPC_FUNCTION", "match_legal_documents")

# Chave de metadata pela qual se filtra por matéria.
#
# `documents` grava `disciplina` (e `area`) em caixa de título. O serviço vinha
# filtrando por `area_direito`, que é a chave da OUTRA tabela — o filtro nunca
# casava nada. Como a RPC compara por contenção JSONB, a comparação é exata:
# a normalização precisa acontecer antes, em `normalizar_disciplina`.
METADATA_DISCIPLINE_KEY = os.getenv("METADATA_DISCIPLINE_KEY", "disciplina")

# Variantes de caixa entre `utils.constants.MATERIAS` e o que está gravado.
# Só os casos em que `.title()` não resolve sozinho.
_DISCIPLINAS_GRAVADAS = {
    "direito do trabalho": "Direito Do Trabalho",
    "direito processual do trabalho": "Direito Processual Do Trabalho",
}


def normalizar_disciplina(disciplina: str) -> str:
    """
    Converte o nome usado pelo serviço para a grafia gravada na base.

    `MATERIAS` escreve "Direito do Trabalho"; a ingestão gravou
    "Direito Do Trabalho". A RPC filtra por contenção JSONB, que é sensível a
    caixa, então sem esta conversão essas duas matérias voltariam vazias.
    """
    return _DISCIPLINAS_GRAVADAS.get((disciplina or "").strip().lower(), disciplina)

# Cache global para cliente e modelo de embedding (inicializado sob demanda)
_supabase_client = None
_embedding_function = None


# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def _get_supabase_client():
    """
    Obtém ou inicializa o cliente Supabase.
    Usa cache global para evitar múltiplas conexões.
    """
    global _supabase_client
    
    if _supabase_client is not None:
        return _supabase_client
    
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")
    
    if not supabase_url or not supabase_key:
        return None
    
    try:
        from supabase import create_client
        _supabase_client = create_client(supabase_url, supabase_key)
        return _supabase_client
    except Exception as e:
        print(f"⚠️ Erro ao criar cliente Supabase: {e}")
        return None


def _get_embedding_function(embedding_model: str = DEFAULT_EMBEDDING_MODEL):
    """
    Obtém ou inicializa a função de embedding, via OpenRouter.

    Sem fallback: qualquer outro modelo produziria vetores em espaço
    incompatível com a base — ver o comentário no fim desta função.
    """
    global _embedding_function
    
    if _embedding_function is not None:
        return _embedding_function
    
    chave = os.getenv("OPENROUTER_API_KEY")
    if not chave:
        print("⚠️ OPENROUTER_API_KEY ausente: embeddings indisponíveis.")
        return None

    try:
        import openai

        class OpenRouterEmbeddingWrapper:
            """
            Embeddings via OpenRouter.

            Antes este wrapper chamava `openai.OpenAI()` sem argumentos, o que
            lê `OPENAI_API_KEY` e vai direto para api.openai.com — enquanto o
            guard acima testava `OPENROUTER_API_KEY`. O descasamento fazia a
            ferramenta parecer configurada enquanto batia numa conta sem
            crédito, e toda busca vetorial devolvia zero.

            `dimensions` só é enviado quando difere do nativo do modelo. Para
            o `text-embedding-3-small`, 1.536 JÁ é o nativo — pedir truncagem
            seria inócuo na melhor hipótese e, se o valor divergisse, criaria
            um espaço vetorial incompatível com a base.
            """

            def __init__(self, model: str = DEFAULT_EMBEDDING_MODEL):
                # O OpenRouter aceita o id com e sem o prefixo do provedor;
                # o prefixo é a forma canônica dele.
                self.model = model if "/" in model else f"openai/{model}"
                self.client = openai.OpenAI(
                    api_key=chave,
                    base_url=OPENROUTER_BASE_URL,
                )

            def embed_query(self, text: str) -> List[float]:
                # `dimensions` só quando o modelo escolhido não for nativamente
                # da dimensionalidade da base. Ver a docstring acima.
                extras = (
                    {}
                    if self.model.endswith("text-embedding-3-small")
                    else {"dimensions": EMBEDDING_DIMENSIONS}
                )
                response = self.client.embeddings.create(
                    input=text,
                    model=self.model,
                    **extras,
                )
                vetor = response.data[0].embedding

                # Falha explícita em vez de busca silenciosamente vazia: um
                # vetor de dimensão errada passa pela RPC e devolve
                # similaridade aleatória, que é como este defeito passou
                # despercebido até 17/08/2026.
                if len(vetor) != EMBEDDING_DIMENSIONS:
                    raise RuntimeError(
                        f"embedding de {len(vetor)} dimensões, esperado "
                        f"{EMBEDDING_DIMENSIONS} — modelo {self.model!r} é "
                        "incompatível com a base vetorial"
                    )
                return vetor

        _embedding_function = OpenRouterEmbeddingWrapper(model=embedding_model)
        return _embedding_function
    except Exception as e:
        print(f"⚠️ Erro ao inicializar embeddings via OpenRouter: {e}")
        return None

    # NÃO existe fallback local.
    #
    # Havia um, para `all-MiniLM-L6-v2`, que produz vetores de 384 dimensões
    # contra a coluna de 1.536 do Supabase — ele nunca poderia casar com a base
    # e só servia para transformar "embeddings fora do ar" em resultado
    # silenciosamente inútil. Sem embedding compatível, a busca falha de forma
    # explícita e a etapa registra a degradação.


def _generate_embedding(text: str, embedding_model: str = DEFAULT_EMBEDDING_MODEL) -> List[float]:
    """Gera embedding para o texto usando a função de embedding disponível."""
    embedding_fn = _get_embedding_function(embedding_model)

    if embedding_fn is None:
        raise RuntimeError(
            "Modelo de embedding não inicializado. Configure OPENROUTER_API_KEY."
        )

    return embedding_fn.embed_query(text)


def _format_search_results(matches: List[Dict], query: str) -> str:
    """
    Formata os resultados da busca vetorial com metadados estruturados.
    
    Cada chunk inclui metadados para rastreabilidade e citação precisa:
    [FONTE], [DOC], [ID], [DATA], [REFERÊNCIA], [TRECHO].
    
    Args:
        matches: Lista de documentos retornados pelo Supabase
        query: Query original da busca
        
    Returns:
        String formatada com os resultados e metadados
    """
    if not matches:
        return f"Nenhum documento encontrado para: '{query}'"
    
    formatted = f"=== BUSCA VETORIAL: '{query}' ({len(matches)} resultados) ===\n\n"
    
    for i, match in enumerate(matches[:10], 1):
        # Extrair metadados do documento
        meta = match.get("metadata", {}) or {}
        
        title = meta.get("title", "Sem título")
        doc_type = meta.get("type", "documento")
        similarity = match.get("similarity", 0.0)
        content = match.get("content", "")
        doc_id = match.get("id", meta.get("doc_id", "N/D"))
        chunk_id = meta.get("chunk_id", meta.get("chunk_index", i))
        date = meta.get("date", meta.get("data", "N/D"))
        tribunal = meta.get("tribunal", meta.get("orgao", ""))
        tema = meta.get("tema", meta.get("topic", ""))
        informativo = meta.get("informativo", meta.get("numero_informativo", ""))
        
        # Construir referência composta
        ref_parts = []
        if tribunal:
            ref_parts.append(tribunal)
        if informativo:
            ref_parts.append(f"Informativo nº {informativo}")
        if tema:
            ref_parts.append(f"Tema: {tema}")
        referencia = " | ".join(ref_parts) if ref_parts else "N/D"
        
        # Formato estruturado com metadados
        formatted += f"--- Resultado {i} (Similaridade: {similarity:.3f}) ---\n"
        formatted += f"[FONTE] {doc_type}\n"
        formatted += f"[DOC] {title}\n"
        formatted += f"[ID] doc_id={doc_id} | chunk_id={chunk_id}\n"
        formatted += f"[DATA] {date}\n"
        formatted += f"[REFERÊNCIA] {referencia}\n"
        formatted += f"[TRECHO] \"{content}\"\n\n"
    
    return formatted


def _execute_vector_search(
    query: str,
    match_count: int = DEFAULT_MATCH_COUNT,
    filter_metadata: dict | None = None,
    embedding_model: str = DEFAULT_EMBEDDING_MODEL
) -> str:
    """
    Executa a busca vetorial no Supabase com logging detalhado.
    
    Args:
        query: Texto da consulta
        match_count: Número máximo de resultados
        filter_metadata: Filtro JSONB para metadados (opcional)
        embedding_model: Modelo de embedding a usar
        
    Returns:
        String formatada com os resultados ou mensagem de erro
    """
    import time

    from loguru import logger
    
    client = _get_supabase_client()
    
    if client is None:
        logger.warning("⚠️ Cliente Supabase não inicializado")
        return (
            "Busca vetorial não disponível - Cliente Supabase não inicializado.\n"
            "Verifique se SUPABASE_URL e SUPABASE_KEY estão configurados no ambiente.\n"
            f"A busca seria para: '{query}'"
        )
    
    try:
        # Log dos parâmetros de busca
        logger.debug("🔍 Parâmetros de busca vetorial:")
        logger.debug(f"   Query: {query}")
        logger.debug(f"   Match Count: {match_count}")
        logger.debug(f"   Filter: {filter_metadata or {}}")
        logger.debug(f"   Embedding Model: {embedding_model}")
        
        # Gerar embedding da query
        tempo_embedding_inicio = time.time()
        query_vector = _generate_embedding(query, embedding_model)
        tempo_embedding = time.time() - tempo_embedding_inicio
        
        logger.debug(f"   ⏱️ Tempo para gerar embedding: {tempo_embedding:.3f}s")
        logger.debug(f"   📊 Dimensões do embedding: {len(query_vector)}")
        
        # Parceiros para a função RPC do Supabase
        # Função: match_legal_documents(query_embedding, match_count, filter)
        params = {
            "query_embedding": query_vector,
            "match_count": match_count,
            "filter": filter_metadata or {}
        }
        
        # Executar busca via RPC
        tempo_rpc_inicio = time.time()
        response = client.rpc(SUPABASE_RPC_FUNCTION, params).execute()
        tempo_rpc = time.time() - tempo_rpc_inicio
        
        matches = response.data if response.data else []

        # Post-filter by similarity threshold
        total_before = len(matches)
        matches = [m for m in matches if m.get("similarity", 0) >= MIN_SIMILARITY_THRESHOLD]
        filtered_out = total_before - len(matches)

        # Log dos resultados
        logger.info("🔍 Busca vetorial concluída:")
        logger.info(f"   📊 Documentos encontrados: {total_before}")
        if filtered_out > 0:
            logger.info(f"   🚫 Filtrados por similaridade < {MIN_SIMILARITY_THRESHOLD}: {filtered_out}")
        logger.info(f"   ✅ Documentos após filtro: {len(matches)}")
        logger.info(f"   ⏱️ Tempo RPC: {tempo_rpc:.3f}s")

        if matches:
            # Log de cada documento retornado
            logger.debug("📄 Documentos retornados:")
            for i, match in enumerate(matches[:5], 1):  # Log dos primeiros 5
                meta = match.get("metadata", {}) or {}
                similarity = match.get("similarity", 0.0)
                source = meta.get("source", meta.get("file_path", "Fonte desconhecida"))
                logger.debug(f"   {i}. Similaridade: {similarity:.4f} | Fonte: {source}")

        return _format_search_results(matches, query)
        
    except Exception as e:
        logger.error(f"❌ Erro na busca vetorial: {e!s}")
        return f"Erro na busca vetorial Supabase para '{query}': {e!s}"



def _execute_vector_search_with_raw(
    query: str,
    match_count: int = DEFAULT_MATCH_COUNT,
    filter_metadata: dict | None = None,
    embedding_model: str = DEFAULT_EMBEDDING_MODEL
) -> tuple:
    """
    Executa a busca vetorial e retorna tanto a string formatada quanto os resultados brutos.
    
    Versão estendida de _execute_vector_search que preserva os dados brutos do Supabase
    para rastreabilidade e observabilidade (referências RAG).
    
    Args:
        query: Texto da consulta
        match_count: Número máximo de resultados
        filter_metadata: Filtro JSONB para metadados (opcional)
        embedding_model: Modelo de embedding a usar
        
    Returns:
        Tupla (string_formatada, lista_resultados_brutos)
        Em caso de erro, lista_resultados_brutos será uma lista vazia
    """
    import time

    from loguru import logger
    
    client = _get_supabase_client()
    
    if client is None:
        logger.warning("⚠️ Cliente Supabase não inicializado")
        msg = (
            "Busca vetorial não disponível - Cliente Supabase não inicializado.\n"
            "Verifique se SUPABASE_URL e SUPABASE_KEY estão configurados no ambiente.\n"
            f"A busca seria para: '{query}'"
        )
        return msg, []
    
    try:
        logger.debug("🔍 Parâmetros de busca vetorial (with_raw):")
        logger.debug(f"   Query: {query}")
        logger.debug(f"   Match Count: {match_count}")
        logger.debug(f"   Filter: {filter_metadata or {}}")
        logger.debug(f"   Embedding Model: {embedding_model}")
        
        # Gerar embedding da query
        tempo_embedding_inicio = time.time()
        query_vector = _generate_embedding(query, embedding_model)
        tempo_embedding = time.time() - tempo_embedding_inicio
        
        logger.debug(f"   ⏱️ Tempo para gerar embedding: {tempo_embedding:.3f}s")
        logger.debug(f"   📊 Dimensões do embedding: {len(query_vector)}")
        
        # Parâmetros para a função RPC do Supabase
        params = {
            "query_embedding": query_vector,
            "match_count": match_count,
            "filter": filter_metadata or {}
        }
        
        # Executar busca via RPC
        tempo_rpc_inicio = time.time()
        response = client.rpc(SUPABASE_RPC_FUNCTION, params).execute()
        tempo_rpc = time.time() - tempo_rpc_inicio
        
        matches = response.data if response.data else []

        # Post-filter by similarity threshold
        total_before = len(matches)
        matches = [m for m in matches if m.get("similarity", 0) >= MIN_SIMILARITY_THRESHOLD]
        filtered_out = total_before - len(matches)

        # Log dos resultados
        logger.info("🔍 Busca vetorial concluída (with_raw):")
        logger.info(f"   📊 Documentos encontrados: {total_before}")
        if filtered_out > 0:
            logger.info(f"   🚫 Filtrados por similaridade < {MIN_SIMILARITY_THRESHOLD}: {filtered_out}")
        logger.info(f"   ✅ Documentos após filtro: {len(matches)}")
        logger.info(f"   ⏱️ Tempo RPC: {tempo_rpc:.3f}s")

        if matches:
            logger.debug("📄 Documentos retornados:")
            for i, match in enumerate(matches[:5], 1):
                meta = match.get("metadata", {}) or {}
                similarity = match.get("similarity", 0.0)
                source = meta.get("source", meta.get("file_path", "Fonte desconhecida"))
                logger.debug(f"   {i}. Similaridade: {similarity:.4f} | Fonte: {source}")

        formatted = _format_search_results(matches, query)
        return formatted, matches
        
    except Exception as e:
        logger.error(f"❌ Erro na busca vetorial (with_raw): {e!s}")
        return f"Erro na busca vetorial Supabase para '{query}': {e!s}", []


# ============================================================================
# FUNÇÃO PRINCIPAL (standalone, sem dependência de LangChain)
# ============================================================================

def supabase_vector_tool(query: str) -> str:
    """
    Ferramenta de busca vetorial semântica em documentos jurídicos via Supabase.
    
    Utilize para encontrar:
    - Documentos similares semanticamente ao tema consultado
    - Precedentes jurisprudenciais relacionados
    - Legislação correlata
    - Doutrina especializada sobre o tema
    
    Args:
        query: Texto da consulta (mínimo 3 caracteres)
        
    Returns:
        String formatada com os resultados da busca
        
    Exemplo:
        resultado = supabase_vector_tool("princípio da boa-fé objetiva")
    """
    # Validação de input
    if not query or not isinstance(query, str) or len(query.strip()) < 3:
        return (
            f"Erro: Consulta de busca inválida ou muito curta. "
            f"Forneça um texto com pelo menos 3 caracteres. Query recebida: '{query}'"
        )
    
    search_query = query.strip()
    
    # Executar busca vetorial
    return _execute_vector_search(search_query)


# ============================================================================
# CLASSE WRAPPER (para compatibilidade com código existente)
# ============================================================================

class SupabaseVectorTool:
    """
    Classe wrapper para compatibilidade com código existente.
    Versão standalone que não depende de LangChain/CrewAI.
    """
    
    # Atributos para compatibilidade com interface de ferramentas
    name: str = "supabase_vector_tool"
    description: str = """
    Ferramenta de busca vetorial semântica em documentos jurídicos via Supabase.
    Utilize para encontrar:
    - Documentos similares semanticamente ao tema consultado
    - Precedentes jurisprudenciais relacionados
    - Legislação correlata
    - Doutrina especializada sobre o tema
    """
    
    def __init__(
        self,
        supabase_url: Optional[str] = None,
        supabase_key: Optional[str] = None,
        embedding_model: str = DEFAULT_EMBEDDING_MODEL,
        match_count: int = DEFAULT_MATCH_COUNT,
        filter_metadata: dict | None = None
    ):
        """
        Inicializa a ferramenta de busca vetorial.
        
        Args:
            supabase_url: URL do projeto Supabase (opcional, usa env var)
            supabase_key: Chave de API do Supabase (opcional, usa env var)
            embedding_model: Modelo para gerar embeddings
            match_count: Número máximo de resultados
            filter_metadata: Filtro JSONB para metadados (opcional)
        """
        # Sobrescrever variáveis de ambiente se fornecidas
        if supabase_url:
            os.environ["SUPABASE_URL"] = supabase_url
        if supabase_key:
            os.environ["SUPABASE_KEY"] = supabase_key
        
        self.embedding_model = embedding_model
        self.match_count = match_count
        self.filter_metadata = filter_metadata
        
        # Inicializar cliente e embedding function sob demanda
        self.client = _get_supabase_client()
        self.embedding_function = _get_embedding_function(embedding_model)
    
    def _run(self, query: str | None = None, *, match_count: int | None = None, filter_metadata: dict | None = None, **kwargs) -> str:
        """
        Executa a busca vetorial (compatibilidade com interface anterior).

        Args:
            query: Texto da consulta
            match_count: Override for match_count (falls back to self.match_count)
            filter_metadata: Override for filter (falls back to self.filter_metadata)
            **kwargs: Argumentos adicionais (para compatibilidade)

        Returns:
            String formatada com os resultados
        """
        # Extrair query de kwargs se não fornecida diretamente
        if not query:
            if 'query' in kwargs:
                query = kwargs['query']
            elif len(kwargs) == 1:
                query = next(iter(kwargs.values()))
            else:
                return "Erro: Query não fornecida."

        return _execute_vector_search(
            query=query,
            match_count=match_count if match_count is not None else self.match_count,
            filter_metadata=filter_metadata if filter_metadata is not None else self.filter_metadata,
            embedding_model=self.embedding_model
        )

    def _run_with_raw(self, query: str | None = None, *, match_count: int | None = None, filter_metadata: dict | None = None, **kwargs) -> tuple:
        """
        Executa a busca vetorial e retorna resultados formatados + brutos.

        Args:
            query: Texto da consulta
            match_count: Override for match_count (falls back to self.match_count)
            filter_metadata: Override for filter (falls back to self.filter_metadata)
            **kwargs: Argumentos adicionais (para compatibilidade)

        Returns:
            Tupla (string_formatada, lista_resultados_brutos)
        """
        if not query:
            if 'query' in kwargs:
                query = kwargs['query']
            elif len(kwargs) == 1:
                query = next(iter(kwargs.values()))
            else:
                return "Erro: Query não fornecida.", []

        return _execute_vector_search_with_raw(
            query=query,
            match_count=match_count if match_count is not None else self.match_count,
            filter_metadata=filter_metadata if filter_metadata is not None else self.filter_metadata,
            embedding_model=self.embedding_model
        )
    
    def invoke(self, query: str) -> str:
        """Interface alternativa para invocar a ferramenta."""
        return self._run(query=query)
    
    def __call__(self, query: str) -> str:
        """Permite usar a instância como função."""
        return self._run(query=query)
