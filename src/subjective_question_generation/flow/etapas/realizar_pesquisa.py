"""
Etapa: Realizar Pesquisa

Coleta informações contextuais para apoiar a geração de questões.
Inclui logs detalhados das queries e resultados da busca vetorial.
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
        tipo_peca = state.tipo_peca
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            logger.info(f"  📚 Disciplina: {disciplina}")
            logger.info(f"  📋 Tipo Questão: {tipo_questao.value}")
            if tipo_peca:
                logger.info(f"  ⚖️ Tipo Peça: {tipo_peca.value}")
        
        # Inicializar ferramenta de busca
        try:
            from ...tools.supabase_vector_tool import SupabaseVectorTool
            from ...models.rag_references import ReferenciasRAGCollection
            vector_tool = SupabaseVectorTool()
            
            # Construir query otimizada para busca vetorial
            query = _construir_query_otimizada(disciplina, tipo_questao.value, tipo_peca)
            
            # ===============================================
            # LOG DETALHADO DA BUSCA VETORIAL
            # ===============================================
            logger.info("=" * 60)
            logger.info("🔍 BUSCA VETORIAL RAG")
            logger.info("=" * 60)
            logger.info(f"📝 QUERY: {query}")
            logger.info(f"🔧 Cliente Supabase: {'✅ Conectado' if vector_tool.client else '❌ Não configurado'}")
            logger.info(f"🧠 Embedding Model: {'✅ Disponível' if vector_tool.embedding_function else '❌ Não disponível'}")
            
            tempo_inicio_busca = time.time()
            
            # Realizar busca com retorno de resultados brutos para rastreabilidade
            resultado_busca, resultados_brutos = vector_tool._run_with_raw(query=query)
            
            tempo_busca = time.time() - tempo_inicio_busca
            
            # Log do resultado
            logger.info("-" * 60)
            logger.info(f"⏱️ Tempo de busca: {tempo_busca:.3f}s")
            logger.info(f"📊 Tamanho do resultado: {len(resultado_busca)} caracteres")
            logger.info(f"📄 Documentos brutos capturados: {len(resultados_brutos)}")
            logger.info("-" * 60)
            
            # Log do conteúdo retornado (primeiras 1000 chars para não poluir logs)
            if len(resultado_busca) > 1000:
                logger.info(f"📄 RESULTADO (primeiros 1000 chars):\n{resultado_busca[:1000]}...")
            else:
                logger.info(f"📄 RESULTADO COMPLETO:\n{resultado_busca}")
            
            # ===============================================
            # CAPTURA DE REFERÊNCIAS RAG PARA OBSERVABILIDADE
            # ===============================================
            colecao_rag = ReferenciasRAGCollection()
            
            if resultados_brutos:
                colecao_rag.adicionar_resultados(query, resultados_brutos)
                logger.info("📚 REFERÊNCIAS RAG CAPTURADAS:")
                logger.info(colecao_rag.resumo_auditoria())
            else:
                logger.warning("⚠️ Nenhum resultado bruto capturado para referências RAG")
            
            logger.info("=" * 60)
            
            contexto_pesquisa = resultado_busca
            fontes_pesquisa = ["Base de Conhecimento Supabase"]
            referencias_rag = [ref.model_dump() for ref in colecao_rag.referencias]
            
            # Verificar se a busca foi bem-sucedida (não é mensagem de erro)
            if "Busca vetorial não disponível" in resultado_busca or "Erro na busca vetorial" in resultado_busca:
                logger.warning("⚠️ Busca vetorial retornou erro ou não está disponível")
                fontes_pesquisa = ["Busca Vetorial Indisponível"]
            else:
                logger.info("✅ Busca vetorial concluída com sucesso")
            
        except Exception as e:
            logger.warning(f"⚠️ Falha ao usar SupabaseVectorTool: {e}")
            logger.info("ℹ️ Usando contexto fallback.")
            
            contexto_pesquisa = f"""
            Nota: Busca vetorial indisponível.
            Contexto relevante para {disciplina}:
            - Legislação aplicável
            - Jurisprudência recente
            - Doutrina consolidada
            """
            fontes_pesquisa = ["Fallback Manual"]
            referencias_rag = []

        # Atualizar estado com resultados da pesquisa
        state.contexto_pesquisa = contexto_pesquisa.strip()
        state.fontes_pesquisa = fontes_pesquisa
        state.referencias_rag = referencias_rag
        state.current_step = "research_completed"
        
        if log_results:
            logger.info("✅ SAÍDA: Pesquisa realizada")
            logger.info(f"  🔍 Contexto: {len(contexto_pesquisa)} chars")
            logger.info(f"  📂 Fontes: {fontes_pesquisa}")
            logger.info(f"  📚 Referências RAG: {len(referencias_rag)} documento(s)")
            logger.info(f"  📊 Current Step: {state.current_step}")
        
    except Exception as e:
        logger.error(f"❌ Erro ao realizar pesquisa: {e}")
        
        # Em caso de erro, definir valores padrão
        state.contexto_pesquisa = ""
        state.fontes_pesquisa = []
        state.current_step = "research_failed"
        
        # Re-raise para que o fluxo trate o erro adequadamente
        raise


def _construir_query_otimizada(disciplina: str, tipo_questao: str, tipo_peca=None) -> str:
    """
    Constrói uma query otimizada para busca vetorial baseada no contexto.
    
    Args:
        disciplina: Disciplina jurídica
        tipo_questao: Tipo de questão (padrao, parecer, peca)
        tipo_peca: Tipo de peça processual (se aplicável)
        
    Returns:
        Query otimizada para busca semântica
    """
    # Base da query
    query_parts = [f"Conceitos fundamentais e jurisprudência sobre {disciplina}"]
    
    # Adicionar contexto específico por tipo de questão
    if tipo_questao == "parecer":
        query_parts.append("Parecer jurídico embasamento legal análise consultiva")
    elif tipo_questao == "peca":
        if tipo_peca:
            peca_str = tipo_peca.value if hasattr(tipo_peca, 'value') else str(tipo_peca)
            query_parts.append(f"Peça processual {peca_str} requisitos legais fundamentação")
        else:
            query_parts.append("Peça processual requisitos legais fundamentação")
    else:
        # Tipo padrão
        query_parts.append("Questões práticas aplicação de institutos jurídicos")
    
    return " ".join(query_parts)