"""
Etapa: Gerar Texto de Apoio

Gera o texto de apoio (caso jurídico, situação fática) usando os prompts selecionados.
Inclui retry com backoff para respostas truncadas.
"""

import time

from loguru import logger

from ...models.schemas import FlowState
from ...question_config.blocos_evidencia import bloco_para_prompt
from ...utils.llms import gemini_flash
from ...utils.prompt_templates import formatar_prompt_com_validacao
from ...utils.uso_tokens import invocar_com_medicao

MIN_TEXTO_APOIO_LENGTH = 500
MAX_RETRIES = 2
RETRY_BACKOFF_SECONDS = 3

# Palavras que indicam spoiler (conclusões, orientações ao aluno)
PALAVRAS_SPOILER = [
    "portanto", "logo", "cabível", "deve-se", "aplica-se",
    "configura-se", "enquadra-se", "conclui-se", "resta configurado",
    "impõe-se", "é de rigor",
]


def _sanitizar_texto_apoio(texto: str) -> str:
    """
    Pós-processamento do texto de apoio para garantir conformidade.
    
    Remove bullets, markdown, dados irrelevantes e loga warnings
    sobre palavras-spoiler detectadas.
    """
    import re
    
    original = texto
    
    # 1. Remover marcadores de bullet points (●, •, -, *) no início de linhas
    texto = re.sub(r'^\s*[●•]\s+', '', texto, flags=re.MULTILINE)
    texto = re.sub(r'^\s*[-\*]\s+', '', texto, flags=re.MULTILINE)
    
    # 2. Remover numeração de listas (1. 2. etc.) no início de linhas
    texto = re.sub(r'^\s*\d+\.\s+', '', texto, flags=re.MULTILINE)
    
    # 3. Remover formatação markdown (**, ##, -, *)
    texto = re.sub(r'\*\*(.+?)\*\*', r'\1', texto)  # Remove bold
    texto = re.sub(r'^#+\s+', '', texto, flags=re.MULTILINE)  # Remove headers
    
    # 4. Remover dados irrelevantes (nº de processo, nome de juiz)
    texto = re.sub(
        r'(?:sob a condução d[oa]\s+)?(?:Ju[ií]z(?:a)?|Desembargador(?:a)?|Dr(?:a)?\.?)\s+[A-Z][a-záéíóúãõâêîôûç]+(?:\s+[A-Z][a-záéíóúãõâêîôûç]+)*',
        '',
        texto
    )
    
    # 5. Normalizar quebras de linha excessivas
    texto = re.sub(r'\n{3,}', '\n\n', texto)
    
    # 6. Detectar e logar palavras-spoiler (warning, não remove)
    for palavra in PALAVRAS_SPOILER:
        if palavra.lower() in texto.lower():
            logger.warning(
                f"⚠️ SPOILER detectado no texto de apoio: '{palavra}' encontrada"
            )
    
    if texto != original:
        logger.info("🔧 Pós-processamento aplicado ao texto de apoio (bullets/markdown removidos)")
    
    return texto.strip()


def _invocar_llm_com_retry(prompt: str, log_results: bool = True) -> str:
    """
    Invoca o LLM com retry automático para respostas truncadas.

    Tenta até MAX_RETRIES vezes adicionais se a resposta for menor
    que MIN_TEXTO_APOIO_LENGTH.

    Returns:
        Texto gerado com tamanho adequado.

    Raises:
        ValueError: Se todas as tentativas retornarem respostas truncadas.
    """
    for attempt in range(1 + MAX_RETRIES):
        try:
            resultado = invocar_com_medicao(gemini_flash, prompt, "gerar_texto_apoio")
            texto = resultado.content.strip() if resultado.content else ""
        except Exception as e:
            if attempt < MAX_RETRIES:
                wait = RETRY_BACKOFF_SECONDS * (attempt + 1)
                logger.warning(
                    f"  Tentativa {attempt + 1} falhou ({type(e).__name__}: {e}). "
                    f"Retry em {wait}s..."
                )
                time.sleep(wait)
                continue
            raise

        if len(texto) >= MIN_TEXTO_APOIO_LENGTH:
            if attempt > 0 and log_results:
                logger.info(
                    f"  Tentativa {attempt + 1} bem-sucedida: {len(texto)} chars"
                )
            return texto

        if attempt < MAX_RETRIES:
            wait = RETRY_BACKOFF_SECONDS * (attempt + 1)
            logger.warning(
                f"  Resposta truncada na tentativa {attempt + 1}: "
                f"{len(texto)} chars (min: {MIN_TEXTO_APOIO_LENGTH}). "
                f"Retry em {wait}s..."
            )
            time.sleep(wait)
        else:
            logger.error(
                f"  Todas as {1 + MAX_RETRIES} tentativas retornaram "
                f"resposta truncada. Ultimo tamanho: {len(texto)} chars"
            )
            raise ValueError(
                f"LLM retornou resposta truncada apos {1 + MAX_RETRIES} "
                f"tentativas ({len(texto)} chars < {MIN_TEXTO_APOIO_LENGTH})"
            )

    # unreachable but satisfies type checker
    raise ValueError("Retry loop exited unexpectedly")


def gerar_texto_apoio(state: FlowState, log_results: bool = True) -> None:
    """
    Gera texto de apoio baseado nos prompts selecionados.

    Args:
        state: Estado do fluxo LangGraph
        log_results: Se deve fazer log dos resultados
    """

    if log_results:
        logger.info("ETAPA: Gerar Texto de Apoio")

    try:
        # Obter dados necessários do state
        disciplina = state.disciplina
        prompts_config = state.prompts or {}
        templates = prompts_config.get("templates", {})
        numero_perguntas = state.numero_perguntas
        numero_quesitos_variaveis = state.numero_quesitos_variaveis

        if log_results:
            logger.info("ENTRADA RECEBIDA:")
            logger.info(f"  Disciplina: {disciplina}")
            logger.info(f"  Templates disponíveis: {list(templates.keys())}")
            logger.info(f"  Número perguntas: {numero_perguntas}")
            logger.info(f"  Número quesitos variáveis: {numero_quesitos_variaveis}")

        # Verificar se temos o prompt necessário
        if "gerar_texto_apoio" not in templates:
            raise ValueError("Prompt essencial não encontrado: gerar_texto_apoio")

        # GERAR TEXTO DE APOIO
        if log_results:
            logger.info("Gerando texto de apoio...")

        # Usar PromptTemplate direto do state
        template_texto_apoio = templates["gerar_texto_apoio"]
        variaveis_texto_apoio = {
            "disciplina": disciplina,
            "contexto_pesquisa": state.contexto_pesquisa or "Nenhum contexto adicional disponível.",
            # O material pesquisado entra como base de conhecimento. É esta linha
            # que fecha a lacuna entre pesquisar as fontes e a questão derivar delas.
            "bloco_evidencia": bloco_para_prompt("texto_apoio", state),
        }
        prompt_texto_apoio = formatar_prompt_com_validacao(
            template_texto_apoio,
            variaveis_texto_apoio,
            "gerar_texto_apoio"
        )

        texto_apoio = _invocar_llm_com_retry(prompt_texto_apoio, log_results)
        
        # Pós-processamento: remover bullets, spoilers, dados irrelevantes
        texto_apoio = _sanitizar_texto_apoio(texto_apoio)
        
        tipo_texto_apoio = "caso_juridico"

        if log_results:
            logger.info(f"Texto de apoio gerado: {len(texto_apoio)} caracteres")
            logger.info("Preview do texto de apoio:")
            preview = texto_apoio[:300] + "..." if len(texto_apoio) > 300 else texto_apoio
            logger.info(f"  {preview}")

        # Salvar no estado
        state.texto_apoio = texto_apoio
        state.tipo_texto_apoio = tipo_texto_apoio
        state.current_step = "support_text_generated"

        if log_results:
            logger.info("SAÍDA: Texto de apoio gerado com sucesso")
            logger.info(f"  Texto apoio: {len(texto_apoio)} chars")
            logger.info(f"  Tipo: {tipo_texto_apoio}")
            logger.info(f"  Current Step: {state.current_step}")

    except Exception as e:
        logger.error(f"Erro ao gerar texto de apoio: {e}")
        raise
