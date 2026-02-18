"""
Etapa: Gerar Texto de Apoio

Gera o texto de apoio (caso jurídico, situação fática) usando os prompts selecionados.
"""

from loguru import logger
from typing import Dict, Any

from ...models.schemas import FlowState
from ...utils.llms import gemini_flash
from ...utils.prompt_templates import formatar_prompt_com_validacao


def gerar_texto_apoio(state: FlowState, log_results: bool = True) -> None:
    """
    Gera texto de apoio baseado nos prompts selecionados.
    
    Args:
        state: Estado do fluxo LangGraph
        log_results: Se deve fazer log dos resultados
    """
    
    if log_results:
        logger.info("🔄 ETAPA: Gerar Texto de Apoio")
    
    try:
        # Obter dados necessários do state
        disciplina = state.disciplina
        prompts_config = state.prompts or {}
        templates = prompts_config.get("templates", {})
        numero_perguntas = state.numero_perguntas
        numero_quesitos_variaveis = state.numero_quesitos_variaveis
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            logger.info(f"  📚 Disciplina: {disciplina}")
            logger.info(f"  📋 Templates disponíveis: {list(templates.keys())}")
            logger.info(f"  📊 Número perguntas: {numero_perguntas}")
            logger.info(f"  📊 Número quesitos variáveis: {numero_quesitos_variaveis}")
        
        # Verificar se temos o prompt necessário
        if "gerar_texto_apoio" not in templates:
            raise ValueError("Prompt essencial não encontrado: gerar_texto_apoio")
        
        # GERAR TEXTO DE APOIO
        if log_results:
            logger.info("📝 Gerando texto de apoio...")
        
        # Usar PromptTemplate direto do state
        template_texto_apoio = templates["gerar_texto_apoio"]
        variaveis_texto_apoio = {
            "disciplina": disciplina,
            "contexto_pesquisa": state.contexto_pesquisa or "Nenhum contexto adicional disponível."
        }
        prompt_texto_apoio = formatar_prompt_com_validacao(
            template_texto_apoio,
            variaveis_texto_apoio,
            "gerar_texto_apoio"
        )
        
        resultado_texto = gemini_flash.invoke(prompt_texto_apoio)
        texto_apoio = resultado_texto.content.strip()
        tipo_texto_apoio = "caso_juridico"
        
        if log_results:
            logger.info(f"✅ Texto de apoio gerado: {len(texto_apoio)} caracteres")
            logger.info(f"📖 Preview do texto de apoio:")
            preview = texto_apoio[:300] + "..." if len(texto_apoio) > 300 else texto_apoio
            logger.info(f"  {preview}")
        
        # Salvar no estado
        state.texto_apoio = texto_apoio
        state.tipo_texto_apoio = tipo_texto_apoio
        state.current_step = "support_text_generated"
        
        if log_results:
            logger.info("✅ SAÍDA: Texto de apoio gerado com sucesso")
            logger.info(f"  📝 Texto apoio: {len(texto_apoio)} chars")
            logger.info(f"  📊 Tipo: {tipo_texto_apoio}")
            logger.info(f"  📊 Current Step: {state.current_step}")
        
        # ✅ FUNÇÃO NÃO RETORNA NADA - MODIFICA O STATE DIRETAMENTE
        
    except Exception as e:
        logger.error(f"❌ Erro ao gerar texto de apoio: {e}")
        raise


