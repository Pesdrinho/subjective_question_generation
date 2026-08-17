#!/usr/bin/env python3
"""
Script de Vetorização de Documentos Jurídicos (Markdown → Supabase pgvector)

Pipeline:
1. Carrega arquivos .md da pasta docs/
2. Realiza chunking com base na estrutura markdown (headers)
3. Chama LLM (via OpenRouter) para gerar resumo/query de cada chunk
4. Vetoriza o resumo com text-embedding-3-large (via OpenRouter)
5. Insere no Supabase na tabela legal_documents (content, metadata, embedding)

Uso:
    python scripts/vectorize_legal_docs.py                  # Processa todos os chunks
    python scripts/vectorize_legal_docs.py --limit 10       # Processa apenas 10 chunks
    python scripts/vectorize_legal_docs.py --limit 5 --dry-run  # Apenas mostra o que seria feito
"""

import argparse
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

# Adicionar o diretório raiz ao path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

# Carregar variáveis de ambiente
from dotenv import load_dotenv

load_dotenv(ROOT_DIR / ".env")


# =============================================================================
# CONFIGURAÇÃO
# =============================================================================

DOCS_DIR = ROOT_DIR / "docs"
EMBEDDING_MODEL = "text-embedding-3-large"
# Precisa casar com a dimensão da coluna pgvector da tabela de destino.
# O nativo do text-embedding-3-large é 3072; a base atual de
# legal_documents está em 3072, e a RPC match_legal_documents espera 1536.
# Ver o comentário em tools/supabase_vector_tool.py.
EMBEDDING_DIMENSIONS = int(os.getenv("EMBEDDING_DIMENSIONS", "3072"))
SUPABASE_TABLE = "legal_documents"
SUPABASE_RPC_FUNCTION = "match_legal_documents"

# OpenRouter config para chamadas LLM
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_MODEL = "openai/gpt-4o-mini"  # Modelo rápido e barato para resumos

# Tamanho mínimo de chunk para processar (em caracteres)
MIN_CHUNK_SIZE = 50


def _set_openrouter_model(model: str):
    """Altera o modelo OpenRouter usado para geração de resumos."""
    global OPENROUTER_MODEL
    OPENROUTER_MODEL = model


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class MarkdownChunk:
    """
    Representa um chunk extraído de um documento markdown de informativo jurídico.
    
    Estrutura esperada dos documentos:
        # ÁREA DO DIREITO       (h1 - área)
        # 2025                  (h1 - ano)
        ## TEMA                 (h2 - tema)
        ### Título do caso      (h3 - julgado = CHUNK)
    """
    content: str              # Texto completo do julgado (limpo)
    area_direito: str         # Ex: "Direito Administrativo"
    ano: str                  # Ex: "2025"
    tema: str                 # Ex: "Administração Pública"
    titulo_caso: str          # Título do h3 (nome do caso)
    referencia_caso: str      # Ex: "ADI 5.705/SC" (extraído do título)
    link_caso: str            # URL do caso no STF
    ods: List[str]            # Objetivos de Desenvolvimento Sustentável
    source_file: str
    chunk_index: int
    
    @property
    def heading_path(self) -> str:
        """Retorna o caminho hierárquico completo."""
        parts = [p for p in [self.area_direito, self.ano, self.tema, self.titulo_caso] if p]
        return " > ".join(parts) if parts else "Sem seção"
    
    @property
    def top_level_subject(self) -> str:
        """Retorna a matéria/área de nível mais alto."""
        return self.area_direito if self.area_direito else "Geral"


@dataclass
class ProcessedChunk:
    """Chunk processado pronto para inserção no Supabase."""
    content: str           # Texto completo do chunk
    metadata: Dict         # Metadados incluindo resumo/query
    embedding: List[float] # Vetor do resumo
    
    def to_supabase_row(self) -> Dict[str, Any]:
        """Converte para o formato de inserção no Supabase."""
        return {
            "content": self.content,
            "metadata": self.metadata,
            "embedding": self.embedding,
        }


# =============================================================================
# ETAPA 1: CARREGAR DOCUMENTOS MARKDOWN
# =============================================================================

def load_markdown_files(docs_dir: Path) -> List[Dict[str, str]]:
    """
    Carrega todos os arquivos .md da pasta docs.
    
    Returns:
        Lista de dicts com 'filename' e 'content'
    """
    if not docs_dir.exists():
        print(f"❌ Pasta '{docs_dir}' não encontrada!")
        print("   Crie a pasta e adicione arquivos .md para vetorizar.")
        sys.exit(1)
    
    md_files = sorted(docs_dir.glob("**/*.md"))
    
    if not md_files:
        print(f"❌ Nenhum arquivo .md encontrado em '{docs_dir}'")
        sys.exit(1)
    
    documents = []
    for filepath in md_files:
        content = filepath.read_text(encoding="utf-8")
        relative_path = filepath.relative_to(docs_dir)
        documents.append({
            "filename": str(relative_path),
            "filepath": str(filepath),
            "content": content,
        })
        print(f"  📄 Carregado: {relative_path} ({len(content):,} caracteres)")
    
    print(f"\n✅ {len(documents)} arquivo(s) carregado(s)")
    return documents


def load_single_file(file_path: str, docs_dir: Path) -> List[Dict[str, str]]:
    """
    Carrega um único arquivo .md para teste.
    
    O arquivo pode ser:
    - Caminho relativo à pasta docs/ (ex: 'informativo_stf.md')
    - Caminho absoluto ou relativo ao diretório atual
    
    Args:
        file_path: Caminho do arquivo
        docs_dir: Diretório base dos documentos
    
    Returns:
        Lista com um único dict de documento
    """
    # Tentar como caminho relativo à pasta docs/
    candidate = docs_dir / file_path
    if candidate.exists():
        filepath = candidate
    else:
        # Tentar como caminho absoluto ou relativo ao cwd
        filepath = Path(file_path).resolve()
    
    if not filepath.exists():
        print(f"❌ Arquivo não encontrado: '{file_path}'")
        print(f"   Tentou em: {docs_dir / file_path}")
        print(f"   Tentou em: {Path(file_path).resolve()}")
        sys.exit(1)
    
    if not filepath.suffix == '.md':
        print(f"❌ O arquivo deve ser .md: '{filepath}'")
        sys.exit(1)
    
    content = filepath.read_text(encoding="utf-8")
    
    # Usar nome relativo à docs_dir se possível, senão o nome do arquivo
    try:
        relative_path = filepath.relative_to(docs_dir)
    except ValueError:
        relative_path = filepath.name
    
    document = {
        "filename": str(relative_path),
        "filepath": str(filepath),
        "content": content,
    }
    print(f"  📄 Carregado: {relative_path} ({len(content):,} caracteres)")
    print("\n✅ 1 arquivo carregado (modo arquivo único)")
    
    return [document]


# =============================================================================
# ETAPA 2: CHUNKING POR ESTRUTURA MARKDOWN (INFORMATIVOS JURÍDICOS)
# =============================================================================

def _clean_markdown_title(title: str) -> str:
    """Remove formatação markdown do título (bold, itálico, etc.)."""
    # Remove ** (bold)
    title = re.sub(r'\*\*(.+?)\*\*', r'\1', title)
    # Remove * (itálico)
    title = re.sub(r'\*(.+?)\*', r'\1', title)
    return title.strip()


def _is_year_header(title: str) -> bool:
    """Verifica se o header h1 é um marcador de ano (ex: '2025')."""
    return bool(re.match(r'^\d{4}$', title.strip()))


def _extract_case_reference(title: str) -> tuple:
    """
    Extrai a referência do caso e o link do título h3.
    
    Exemplo de input:
        'Sistemas de controle... \\- [ADI 5.705/SC](https://portal.stf...)'
    
    Returns:
        (referencia_caso, link_caso)
        Ex: ('ADI 5.705/SC', 'https://portal.stf...')
    """
    # Padrão: [REFERÊNCIA](URL)
    link_pattern = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')
    match = link_pattern.search(title)
    
    if match:
        referencia = match.group(1).strip()
        link = match.group(2).strip()
        return referencia, link
    
    return "", ""


def _extract_title_text(title: str) -> str:
    """
    Extrai apenas o texto descritivo do título h3, removendo a referência do caso.
    
    Exemplo:
        'Sistemas de controle... \\- [ADI 5.705/SC](...)' → 'Sistemas de controle...'
    """
    # Remover tudo a partir de \- [  ou  - [
    cleaned = re.split(r'\s*\\?-\s*\[', title)[0]
    return _clean_markdown_title(cleaned).strip()


def _extract_ods(text: str) -> List[str]:
    """
    Extrai os números ODS (Objetivos de Desenvolvimento Sustentável) do texto.
    
    Exemplo de input:
        '**ODS:** [16](http://...) e [10](http://...)'
    Returns:
        ['16', '10']
    """
    ods_line_match = re.search(r'\*\*ODS:\*\*(.+?)(?:\n|$)', text)
    if not ods_line_match:
        return []
    
    ods_content = ods_line_match.group(1)
    # Extrair números de links [16](url)
    return re.findall(r'\[(\d+)\]', ods_content)


def _clean_chunk_content(text: str) -> str:
    """
    Limpa o conteúdo do chunk removendo artefatos de formatação.
    
    Remove:
    - Referências de imagem: ![][imageN]
    - Links de Sumário
    - Linhas vazias excessivas
    """
    # Remover referências de imagem ![][imageN] ou ![alt](url)
    text = re.sub(r'!\[[^\]]*\]\[[^\]]*\]', '', text)
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)
    
    # Remover linhas de Sumário: [Sumário](url)
    text = re.sub(r'^\[Sumário\]\([^)]*\)\s*$', '', text, flags=re.MULTILINE)
    
    # Remover notas de rodapé inline [^N]
    # (mantemos o texto, apenas removemos a referência)
    text = re.sub(r'\[\^\d+\]', '', text)
    
    # Normalizar múltiplas linhas vazias em no máximo duas
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    return text.strip()


def chunk_markdown(document: Dict[str, str]) -> List[MarkdownChunk]:
    """
    Divide um documento de informativo jurídico em chunks baseado na hierarquia:
    
    Estrutura esperada:
        # ÁREA DO DIREITO       (h1 - contexto: área)
        # 2025                  (h1 - contexto: ano)
        ## TEMA                 (h2 - contexto: tema)
        ### Título do caso      (h3 - JULGADO = cada h3 vira um CHUNK)
            conteúdo...         (tudo até o próximo h3/h2/h1)
    
    Cada ### (h3) com seu conteúdo é um chunk completo representando um julgado.
    Os h1 e h2 NÃO geram chunks — apenas fornecem contexto hierárquico.
    """
    content = document["content"]
    filename = document["filename"]
    
    # Regex para encontrar headers markdown (# até ######)
    header_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
    
    # Encontrar todas as posições de headers
    headers = []
    for match in header_pattern.finditer(content):
        level = len(match.group(1))
        title = match.group(2).strip()
        headers.append({
            "level": level,
            "title": title,
            "start": match.start(),
            "end": match.end(),
        })
    
    if not headers:
        # Documento sem headers → chunk único
        if len(content.strip()) >= MIN_CHUNK_SIZE:
            return [MarkdownChunk(
                content=_clean_chunk_content(content.strip()),
                area_direito="",
                ano="",
                tema="",
                titulo_caso=Path(filename).stem,
                referencia_caso="",
                link_caso="",
                ods=[],
                source_file=filename,
                chunk_index=0,
            )]
        return []
    
    chunks = []
    chunk_index = 0
    
    # Estado de contexto hierárquico (atualizado ao percorrer h1 e h2)
    current_area = ""
    current_ano = ""
    current_tema = ""
    
    for i, header in enumerate(headers):
        level = header["level"]
        title = header["title"]
        
        # --- h1: Área do Direito ou Ano ---
        if level == 1:
            clean_title = _clean_markdown_title(title)
            if _is_year_header(clean_title):
                current_ano = clean_title
            else:
                current_area = clean_title
            # h1 NÃO gera chunk
            continue
        
        # --- h2: Tema ---
        if level == 2:
            current_tema = _clean_markdown_title(title)
            # h2 NÃO gera chunk
            continue
        
        # --- h3 (ou maior): Julgado = CHUNK ---
        # Determinar o conteúdo: do fim do header até o próximo h1/h2/h3
        content_start = header["end"]
        content_end = len(content)
        for j in range(i + 1, len(headers)):
            next_level = headers[j]["level"]
            if next_level <= level:  # Próximo header de mesmo nível ou superior
                content_end = headers[j]["start"]
                break
        
        chunk_text = content[content_start:content_end].strip()
        
        # Extrair metadados do título e conteúdo
        referencia_caso, link_caso = _extract_case_reference(title)
        titulo_caso = _extract_title_text(title)
        ods = _extract_ods(chunk_text)
        
        # Limpar o conteúdo
        cleaned_content = _clean_chunk_content(chunk_text)
        
        # Só criar chunk se tiver conteúdo significativo
        if len(cleaned_content) >= MIN_CHUNK_SIZE:
            chunks.append(MarkdownChunk(
                content=cleaned_content,
                area_direito=current_area,
                ano=current_ano,
                tema=current_tema,
                titulo_caso=titulo_caso,
                referencia_caso=referencia_caso,
                link_caso=link_caso,
                ods=ods,
                source_file=filename,
                chunk_index=chunk_index,
            ))
            chunk_index += 1
    
    return chunks


def chunk_all_documents(documents: List[Dict[str, str]]) -> List[MarkdownChunk]:
    """Aplica chunking em todos os documentos."""
    all_chunks = []
    for doc in documents:
        chunks = chunk_markdown(doc)
        print(f"  📋 {doc['filename']}: {len(chunks)} chunk(s)")
        for c in chunks[:3]:  # Preview dos primeiros 3 de cada arquivo
            print(f"      └─ [{c.referencia_caso or 'S/Ref'}] {c.titulo_caso[:60]}")
        if len(chunks) > 3:
            print(f"      └─ ... e mais {len(chunks) - 3} julgado(s)")
        all_chunks.extend(chunks)
    
    print(f"\n✅ Total: {len(all_chunks)} julgado(s)/chunk(s) gerado(s)")
    return all_chunks


# =============================================================================
# ETAPA 3: RESUMO VIA LLM (OpenRouter)
# =============================================================================

def get_openrouter_client():
    """Cria um cliente OpenAI apontando para o OpenRouter."""
    import openai
    
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        print("❌ OPENROUTER_API_KEY não configurada no .env")
        sys.exit(1)
    
    return openai.OpenAI(
        base_url=OPENROUTER_BASE_URL,
        api_key=api_key,
    )


def generate_chunk_summary(
    client,
    chunk: MarkdownChunk,
    retry_count: int = 3,
) -> str:
    """
    Usa LLM via OpenRouter para gerar um resumo/query do chunk.
    
    O resumo deve:
    - Conter a matéria/área jurídica
    - Descrever o contexto de uso do texto
    - Ser formatado como uma query de busca semântica
    """
    system_prompt = """Você é um especialista em indexação de documentos jurídicos.
Sua tarefa é analisar um trecho de texto jurídico e gerar um RESUMO DESCRITIVO 
que será usado como query de busca vetorial.

O resumo DEVE:
1. Identificar a MATÉRIA/ÁREA JURÍDICA (ex: Direito Civil, Direito Penal, Processual Civil, etc.)
2. Descrever o TEMA CENTRAL do trecho
3. Indicar o CONTEXTO DE USO (ex: fundamentação de recurso, conceituação doutrinária, etc.)
4. Ser escrito em formato de DESCRIÇÃO para indexação (não como pergunta)

Formato de saída (apenas o texto do resumo, sem formatação extra):
[Área do Direito] - [Tema central] - [Contexto de uso/aplicação]

Exemplos:
- "Direito Processual Civil - Recurso Especial - Requisitos de admissibilidade e prequestionamento da matéria federal segundo jurisprudência do STJ"
- "Direito Civil - Responsabilidade civil objetiva - Conceito doutrinário sobre responsabilidade independente de culpa aplicável a relações de consumo"
- "Direito Constitucional - Princípio da proporcionalidade - Critérios de aplicação na ponderação de direitos fundamentais em sede de controle de constitucionalidade"
"""

    user_prompt = f"""Analise o trecho abaixo e gere o resumo descritivo para indexação.

**Área do Direito:** {chunk.area_direito or 'Não identificada'}
**Ano:** {chunk.ano or 'Não identificado'}
**Tema:** {chunk.tema or 'Não identificado'}
**Caso:** {chunk.titulo_caso}
**Referência:** {chunk.referencia_caso or 'Não identificada'}
**Arquivo de origem:** {chunk.source_file}

---
TEXTO:
{chunk.content[:3000]}
---

Gere APENAS o resumo descritivo, sem explicações adicionais."""

    for attempt in range(retry_count):
        try:
            response = client.chat.completions.create(
                model=OPENROUTER_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=300,
            )
            summary = response.choices[0].message.content.strip()
            # Remover aspas envolventes se houver
            summary = summary.strip('"').strip("'")
            return summary
        
        except Exception as e:
            if attempt < retry_count - 1:
                wait_time = 2 ** attempt
                print(f"    ⚠️ Erro na chamada LLM (tentativa {attempt + 1}): {e}")
                print(f"    ⏳ Aguardando {wait_time}s antes de tentar novamente...")
                time.sleep(wait_time)
            else:
                print(f"    ❌ Falha definitiva na chamada LLM: {e}")
                # Fallback: usar o heading_path como resumo
                return f"{chunk.top_level_subject} - {chunk.heading_path} - Conteúdo de {chunk.source_file}"


def generate_summaries(
    chunks: List[MarkdownChunk],
    limit: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Gera resumos para todos os chunks usando LLM via OpenRouter.
    
    Args:
        chunks: Lista de chunks para processar
        limit: Limite de chunks a processar (None = todos)
    
    Returns:
        Lista de dicts com 'chunk' e 'summary'
    """
    client = get_openrouter_client()
    
    chunks_to_process = chunks[:limit] if limit else chunks
    results = []
    
    print(f"\n🤖 Gerando resumos via LLM (OpenRouter - {OPENROUTER_MODEL})...")
    print(f"   Chunks a processar: {len(chunks_to_process)}")
    
    for i, chunk in enumerate(chunks_to_process):
        print(f"\n  [{i+1}/{len(chunks_to_process)}] 📝 {chunk.heading_path}")
        print(f"    📏 Tamanho: {len(chunk.content):,} caracteres")
        
        summary = generate_chunk_summary(client, chunk)
        print(f"    ✅ Resumo: {summary[:100]}...")
        
        results.append({
            "chunk": chunk,
            "summary": summary,
        })
        
        # Rate limiting suave
        if i < len(chunks_to_process) - 1:
            time.sleep(0.5)
    
    print(f"\n✅ {len(results)} resumo(s) gerado(s)")
    return results


# =============================================================================
# ETAPA 4: VETORIZAÇÃO DO RESUMO (OpenAI text-embedding-3-large)
# =============================================================================

def get_embedding_client():
    """
    Cliente de embeddings — também via OpenRouter.

    Antes isto criava `openai.OpenAI()` sem argumentos, indo direto para
    api.openai.com com a `OPENAI_API_KEY`. Todo acesso a modelo passa pelo
    OpenRouter, que expõe /embeddings com contrato compatível.
    """
    return get_openrouter_client()


def generate_embedding(client, text: str, retry_count: int = 3) -> List[float]:
    """
    Gera embedding de um texto usando text-embedding-3-large.
    
    Args:
        client: Cliente OpenAI
        text: Texto para vetorizar
        retry_count: Número de tentativas
    
    Returns:
        Lista de floats representando o vetor
    """
    for attempt in range(retry_count):
        try:
            response = client.embeddings.create(
                input=text,
                model=EMBEDDING_MODEL if "/" in EMBEDDING_MODEL else f"openai/{EMBEDDING_MODEL}",
                dimensions=EMBEDDING_DIMENSIONS,
            )
            return response.data[0].embedding
        
        except Exception as e:
            if attempt < retry_count - 1:
                wait_time = 2 ** attempt
                print(f"    ⚠️ Erro na vetorização (tentativa {attempt + 1}): {e}")
                time.sleep(wait_time)
            else:
                raise RuntimeError(f"Falha ao gerar embedding: {e}") from e


def vectorize_summaries(
    summarized_chunks: List[Dict[str, Any]],
) -> List[ProcessedChunk]:
    """
    Vetoriza os resumos e monta os ProcessedChunks para inserção.
    
    Para cada chunk:
    - embedding = vetorização do resumo (query)
    - content = texto completo do chunk
    - metadata = {resumo, hierarquia, arquivo, etc.}
    """
    embedding_client = get_embedding_client()
    processed = []
    
    print(f"\n🧠 Vetorizando resumos com {EMBEDDING_MODEL}...")
    
    for i, item in enumerate(summarized_chunks):
        chunk: MarkdownChunk = item["chunk"]
        summary: str = item["summary"]
        
        print(f"  [{i+1}/{len(summarized_chunks)}] 🔢 Vetorizando: {summary[:80]}...")
        
        # Gerar embedding do resumo
        embedding = generate_embedding(embedding_client, summary)
        
        # Montar metadata com campos específicos do informativo jurídico
        metadata = {
            "resumo_query": summary,
            "area_direito": chunk.area_direito,
            "ano": chunk.ano,
            "tema": chunk.tema,
            "titulo_caso": chunk.titulo_caso,
            "referencia_caso": chunk.referencia_caso,
            "link_caso": chunk.link_caso,
            "ods": chunk.ods,
            "secao_documento": chunk.heading_path,
            "source_file": chunk.source_file,
            "chunk_index": chunk.chunk_index,
            "content_length": len(chunk.content),
            "embedding_model": EMBEDDING_MODEL,
            "llm_model_summary": OPENROUTER_MODEL,
            "processed_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        
        processed.append(ProcessedChunk(
            content=chunk.content,
            metadata=metadata,
            embedding=embedding,
        ))
        
        print(f"    ✅ Dimensões: {len(embedding)}")
        
        # Rate limiting suave
        if i < len(summarized_chunks) - 1:
            time.sleep(0.3)
    
    print(f"\n✅ {len(processed)} chunk(s) vetorizado(s)")
    return processed


# =============================================================================
# ETAPA 5: INSERÇÃO NO SUPABASE
# =============================================================================

def get_supabase_client():
    """Cria cliente Supabase."""
    from supabase import create_client
    
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    
    if not url or not key:
        print("❌ SUPABASE_URL e/ou SUPABASE_KEY não configurados no .env")
        sys.exit(1)
    
    return create_client(url, key)


def insert_into_supabase(
    processed_chunks: List[ProcessedChunk],
    dry_run: bool = False,
    batch_size: int = 20,
) -> int:
    """
    Insere os chunks processados na tabela legal_documents do Supabase.
    
    Args:
        processed_chunks: Chunks prontos para inserção
        dry_run: Se True, apenas mostra o que seria inserido
        batch_size: Quantidade de registros por batch insert
    
    Returns:
        Quantidade de registros inseridos
    """
    if dry_run:
        print(f"\n🔍 [DRY RUN] Mostrando o que seria inserido na tabela '{SUPABASE_TABLE}':")
        for i, chunk in enumerate(processed_chunks):
            print(f"\n  --- Registro {i+1} ---")
            print(f"  📄 Content: {chunk.content[:150]}...")
            print("  📋 Metadata:")
            for key, val in chunk.metadata.items():
                if key == "hierarquia_headers":
                    print(f"     {key}: {' > '.join(val)}")
                else:
                    val_str = str(val)
                    print(f"     {key}: {val_str[:100]}")
            print(f"  🔢 Embedding: [{len(chunk.embedding)} dimensões]")
        
        print(f"\n✅ [DRY RUN] {len(processed_chunks)} registro(s) seriam inseridos")
        return 0
    
    client = get_supabase_client()
    inserted_count = 0
    
    print(f"\n💾 Inserindo {len(processed_chunks)} registro(s) na tabela '{SUPABASE_TABLE}'...")
    
    # Inserir em batches
    for batch_start in range(0, len(processed_chunks), batch_size):
        batch = processed_chunks[batch_start:batch_start + batch_size]
        batch_end = min(batch_start + batch_size, len(processed_chunks))
        
        print(f"  📦 Batch {batch_start + 1}-{batch_end}...")
        
        rows = [chunk.to_supabase_row() for chunk in batch]
        
        try:
            response = client.table(SUPABASE_TABLE).insert(rows).execute()
            
            if response.data:
                inserted_count += len(response.data)
                print(f"    ✅ {len(response.data)} registro(s) inserido(s)")
            else:
                print("    ⚠️ Resposta sem dados retornados")
                inserted_count += len(rows)  # Assume sucesso
                
        except Exception as e:
            print(f"    ❌ Erro ao inserir batch: {e}")
            # Tentar inserir um a um no fallback
            print("    🔄 Tentando inserção individual...")
            for j, row in enumerate(rows):
                try:
                    client.table(SUPABASE_TABLE).insert(row).execute()
                    inserted_count += 1
                    print(f"      ✅ Registro {batch_start + j + 1} inserido")
                except Exception as e2:
                    print(f"      ❌ Registro {batch_start + j + 1} falhou: {e2}")
    
    print(f"\n✅ {inserted_count} registro(s) inserido(s) com sucesso na tabela '{SUPABASE_TABLE}'")
    return inserted_count


# =============================================================================
# PIPELINE PRINCIPAL
# =============================================================================

def run_pipeline(
    limit: Optional[int] = None,
    dry_run: bool = False,
    docs_dir: Optional[str] = None,
    single_file: Optional[str] = None,
):
    """
    Executa o pipeline completo de vetorização.
    
    Args:
        limit: Número máximo de chunks a processar (None = todos)
        dry_run: Se True, apenas mostra o que seria feito sem inserir
        docs_dir: Diretório dos documentos (padrão: docs/)
        single_file: Arquivo único para processar (padrão: None = todos)
    """
    start_time = time.time()
    
    print("=" * 70)
    print("🚀 PIPELINE DE VETORIZAÇÃO DE DOCUMENTOS JURÍDICOS")
    print("=" * 70)
    print(f"  📁 Diretório: {docs_dir or DOCS_DIR}")
    if single_file:
        print(f"  📄 Arquivo único: {single_file}")
    print(f"  🧠 Modelo Embedding: {EMBEDDING_MODEL}")
    print(f"  🤖 Modelo LLM (resumo): {OPENROUTER_MODEL} (via OpenRouter)")
    print(f"  💾 Tabela Supabase: {SUPABASE_TABLE}")
    print(f"  🔍 Função de busca: {SUPABASE_RPC_FUNCTION}")
    print(f"  📊 Limite de chunks: {'Todos' if limit is None else limit}")
    print(f"  🏃 Modo: {'DRY RUN (sem inserção)' if dry_run else 'PRODUÇÃO (inserção real)'}")
    print("=" * 70)
    
    # --- Etapa 1: Carregar documentos ---
    print("\n📂 ETAPA 1: Carregando documentos markdown...")
    target_dir = Path(docs_dir) if docs_dir else DOCS_DIR
    if single_file:
        documents = load_single_file(single_file, target_dir)
    else:
        documents = load_markdown_files(target_dir)
    
    # --- Etapa 2: Chunking ---
    print("\n✂️  ETAPA 2: Realizando chunking por estrutura markdown...")
    all_chunks = chunk_all_documents(documents)
    
    if not all_chunks:
        print("❌ Nenhum chunk válido gerado. Verifique os documentos.")
        sys.exit(1)
    
    # Aplicar limite
    chunks_to_process = all_chunks[:limit] if limit else all_chunks
    
    if limit and limit < len(all_chunks):
        print(f"\n⚠️  Limite aplicado: processando {limit} de {len(all_chunks)} chunks")
    
    # Mostrar preview dos chunks
    print("\n📋 Preview dos julgados:")
    for i, chunk in enumerate(chunks_to_process[:5]):
        ref = f"[{chunk.referencia_caso}]" if chunk.referencia_caso else ""
        print(f"  {i+1}. {ref} {chunk.titulo_caso[:70]}")
        print(f"     {chunk.area_direito} > {chunk.tema} ({len(chunk.content):,} chars)")
    if len(chunks_to_process) > 5:
        print(f"  ... e mais {len(chunks_to_process) - 5} julgado(s)")
    
    # --- Etapa 3: Resumos via LLM (OpenRouter) ---
    print("\n\n🤖 ETAPA 3: Gerando resumos via LLM (OpenRouter)...")
    summarized_chunks = generate_summaries(chunks_to_process, limit=None)
    
    # --- Etapa 4: Vetorização ---
    print("\n\n🧠 ETAPA 4: Vetorizando resumos com OpenAI...")
    processed_chunks = vectorize_summaries(summarized_chunks)
    
    # --- Etapa 5: Inserção no Supabase ---
    print("\n\n💾 ETAPA 5: Inserindo no Supabase...")
    inserted = insert_into_supabase(processed_chunks, dry_run=dry_run)
    
    # --- Resumo final ---
    elapsed = time.time() - start_time
    print("\n")
    print("=" * 70)
    print("📊 RESUMO DA EXECUÇÃO")
    print("=" * 70)
    print(f"  📄 Documentos carregados: {len(documents)}")
    print(f"  ✂️  Chunks gerados (total): {len(all_chunks)}")
    print(f"  🤖 Resumos gerados: {len(summarized_chunks)}")
    print(f"  🧠 Embeddings criados: {len(processed_chunks)}")
    print(f"  💾 Registros inseridos: {inserted if not dry_run else 'N/A (dry run)'}")
    print(f"  ⏱️  Tempo total: {elapsed:.1f}s")
    print(f"  📊 Tabela: {SUPABASE_TABLE}")
    print(f"  🔍 Função de busca: {SUPABASE_RPC_FUNCTION}")
    print("=" * 70)
    
    return processed_chunks


# =============================================================================
# CLI
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Vetorização de documentos jurídicos (Markdown → Supabase pgvector)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos:
  python scripts/vectorize_legal_docs.py                     Processa todos os chunks
  python scripts/vectorize_legal_docs.py --limit 10          Processa apenas 10 chunks
  python scripts/vectorize_legal_docs.py --limit 5 --dry-run Mostra preview sem inserir
  python scripts/vectorize_legal_docs.py --file informativo_stf.md --dry-run  Testa um arquivo
  python scripts/vectorize_legal_docs.py --docs-dir ./meus_docs  Usa outra pasta
        """,
    )
    
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=None,
        help="Número máximo de chunks a processar (padrão: todos)",
    )
    
    parser.add_argument(
        "--file", "-f",
        type=str,
        default=None,
        help="Arquivo .md específico para processar (nome relativo à pasta docs/ ou caminho completo)",
    )
    
    parser.add_argument(
        "--dry-run", "-d",
        action="store_true",
        default=False,
        help="Apenas mostra o que seria feito, sem inserir no Supabase",
    )
    
    parser.add_argument(
        "--docs-dir",
        type=str,
        default=None,
        help=f"Diretório dos documentos markdown (padrão: {DOCS_DIR})",
    )
    
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help=f"Modelo LLM para resumos via OpenRouter (padrão: {OPENROUTER_MODEL})",
    )
    
    args = parser.parse_args()
    
    # Atualizar modelo se especificado via CLI
    if args.model:
        _set_openrouter_model(args.model)
    
    # Executar pipeline
    run_pipeline(
        limit=args.limit,
        dry_run=args.dry_run,
        docs_dir=args.docs_dir,
        single_file=args.file,
    )


if __name__ == "__main__":
    main()

