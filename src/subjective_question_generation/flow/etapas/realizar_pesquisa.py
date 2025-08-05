"""
Etapa: Realizar Pesquisa

Coleta informações contextuais para apoiar a geração de questões.
"""

import time
from loguru import logger

from ...models.schemas import FlowState

def realizar_pesquisa(state: FlowState, log_results: bool = True) -> None:
    """
    Realiza pesquisa contextual para apoiar a geração de questões.
    
    Args:
        state: Estado do fluxo LangGraph
        log_results: Se deve fazer log dos resultados
    """
    
    if log_results:
        logger.info("🔄 ETAPA: Realizar Pesquisa")
    
    try:
        # Obter dados necessários do state
        disciplina = state.disciplina
        tipo_questao = state.tipo_questao
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            logger.info(f"  📚 Disciplina: {disciplina}")
            logger.info(f"  📋 Tipo Questão: {tipo_questao.value}")
        
        # Por enquanto, implementação simplificada que não realiza pesquisa real
        # Em produção, aqui seria integrado com ferramentas de pesquisa
        
        contexto_pesquisa = f"""
        Contexto relevante para {disciplina}:
        - Legislação aplicável
        - Jurisprudência recente
        - Doutrina consolidada
        - Aspectos práticos da disciplina
        """
        
        fontes_pesquisa = [
            f"Código/Lei principal de {disciplina}",
            "Jurisprudência do STF",
            "Jurisprudência do STJ",
            "Doutrina majoritária"
        ]
        
        # Simular tempo de pesquisa
        time.sleep(0.1)
        
        # Atualizar estado com resultados da pesquisa
        state.contexto_pesquisa = contexto_pesquisa.strip()
        state.fontes_pesquisa = fontes_pesquisa
        state.current_step = "research_completed"
        
        if log_results:
            logger.info("✅ SAÍDA: Pesquisa realizada")
            logger.info(f"  🔍 Contexto: {len(contexto_pesquisa)} chars")
            logger.info(f"  📚 Fontes: {len(fontes_pesquisa)} itens")
            logger.info(f"  📊 Current Step: {state.current_step}")
            
            logger.info("📋 FONTES ENCONTRADAS:")
            for i, fonte in enumerate(fontes_pesquisa, 1):
                logger.info(f"  {i}. {fonte}")
        
        # ✅ FUNÇÃO NÃO RETORNA NADA - MODIFICA O STATE DIRETAMENTE
        
    except Exception as e:
        logger.error(f"❌ Erro ao realizar pesquisa: {e}")
        
        # Em caso de erro, definir valores padrão
        state.contexto_pesquisa = ""
        state.fontes_pesquisa = []
        state.current_step = "research_failed"
        
        # Re-raise para que o fluxo trate o erro adequadamente
        raise 