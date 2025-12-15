"""
Etapa: Gerar Resposta

Gera padrão de resposta baseado no texto de apoio e perguntas.
"""

from loguru import logger

from ...models.schemas import FlowState
from ...utils.llms import gemini_flash, grok_4_1
from ...utils.prompt_templates import (
    criar_prompt_padrao_resposta,
    formatar_prompt_com_validacao
)

def gerar_resposta(state: FlowState, log_results: bool = True) -> None:
    """
    Gera padrão de resposta baseado nas questões geradas e contexto.
    
    Args:
        state: Estado do fluxo LangGraph
        log_results: Se deve fazer log dos resultados
    """
    
    if log_results:
        logger.info("🔄 ETAPA: Gerar Resposta")
    
    try:
        # Obter dados necessários do state
        disciplina = state.disciplina
        texto_apoio = state.texto_apoio
        perguntas = state.perguntas
        prompts_config = state.prompts or {}
        templates = prompts_config.get("templates", {})
        numero_perguntas = state.numero_perguntas
        numero_quesitos_variaveis = state.numero_quesitos_variaveis
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            logger.info(f"  📚 Disciplina: {disciplina}")
            logger.info(f"  📝 Texto apoio: {len(texto_apoio)} chars")
            logger.info(f"  ❓ Perguntas: {len(perguntas)} itens")
            logger.info(f"  📊 Número perguntas: {numero_perguntas}")
            logger.info(f"  📊 Número quesitos variáveis: {numero_quesitos_variaveis}")
        
        # Verificar se temos o prompt necessário
        if "gerar_padrao_resposta" not in templates:
            raise ValueError("Prompt para geração de padrão de resposta não encontrado")
        
        # Construir contexto das perguntas
        perguntas_texto = "\n".join([f"{i+1}. {p}" for i, p in enumerate(perguntas)])
        
        # GERAR PADRÃO DE RESPOSTA
        if log_results:
            logger.info("📋 Gerando padrão de resposta...")
        
        # Usar PromptTemplate direto do state
        template_resposta = templates["gerar_padrao_resposta"]
        variaveis_resposta = {
            "disciplina": disciplina,
            "texto_apoio": texto_apoio,
            "perguntas": perguntas_texto,
            "numero_perguntas": numero_perguntas,
            "numero_quesitos_variaveis": numero_quesitos_variaveis
        }
        prompt_resposta = formatar_prompt_com_validacao(
            template_resposta,
            variaveis_resposta,
            "gerar_padrao_resposta"
        )
        
        resultado_resposta = grok_4_1.invoke(prompt_resposta)
        padrao_resposta = resultado_resposta.content.strip()
        
        if log_results:
            logger.info(f"✅ Padrão de resposta gerado: {len(padrao_resposta)} caracteres")
        
        # Salvar no estado
        state.padrao_resposta = padrao_resposta
        state.current_step = "answer_generated"
        
        if log_results:
            logger.info("✅ SAÍDA: Padrão de resposta gerado com sucesso")
            logger.info(f"  📋 Padrão resposta: {len(padrao_resposta)} chars")
            preview = padrao_resposta[:200] + "..." if len(padrao_resposta) > 200 else padrao_resposta
            logger.info(f"  📖 Preview: {preview}")
            logger.info(f"  📊 Current Step: {state.current_step}")
        
        
    except Exception as e:
        logger.error(f"❌ Erro ao gerar resposta: {e}")
        raise 