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
        
        # Inicializar ferramenta de busca vetorial
        try:
            from ...models.rag_references import ReferenciasRAGCollection
            from ...tools.supabase_vector_tool import SupabaseVectorTool
            vector_tool = SupabaseVectorTool()

            # Build multiple queries aligned with vectorized summary format
            queries = _construir_query_otimizada(disciplina, tipo_questao.value, tipo_peca)

            # ===============================================
            # LOG DETALHADO DA BUSCA VETORIAL (multi-query)
            # ===============================================
            logger.info("=" * 60)
            logger.info("🔍 BUSCA VETORIAL RAG (multi-query)")
            logger.info("=" * 60)
            for idx, q in enumerate(queries, 1):
                logger.info(f"📝 QUERY {idx}: {q}")
            logger.info(f"🔧 Cliente Supabase: {'✅ Conectado' if vector_tool.client else '❌ Não configurado'}")
            logger.info(f"🧠 Embedding Model: {'✅ Disponível' if vector_tool.embedding_function else '❌ Não disponível'}")

            tempo_inicio_busca = time.time()

            # Metadata filter by discipline
            filter_metadata = {"area_direito": disciplina}

            # Execute each query, aggregate & deduplicate results
            all_formatted_parts: list[str] = []
            all_raw_matches: list[dict] = []
            seen_sources: set[str] = set()

            colecao_rag = ReferenciasRAGCollection()

            for idx, query in enumerate(queries, 1):
                logger.info(f"--- Executando query {idx}/{len(queries)} ---")
                resultado_busca, resultados_brutos = vector_tool._run_with_raw(
                    query=query,
                    match_count=5,
                    filter_metadata=filter_metadata,
                )

                # Deduplicate by source_file / file_path
                novos = []
                for match in resultados_brutos:
                    meta = match.get("metadata", {}) or {}
                    source_key = meta.get("source_file") or meta.get("source") or meta.get("file_path", "")
                    chunk_id = meta.get("chunk_id", "")
                    dedup_key = f"{source_key}::{chunk_id}" if chunk_id else source_key
                    if dedup_key and dedup_key in seen_sources:
                        continue
                    if dedup_key:
                        seen_sources.add(dedup_key)
                    novos.append(match)

                all_raw_matches.extend(novos)
                if novos:
                    all_formatted_parts.append(resultado_busca)
                    colecao_rag.adicionar_resultados(query, novos)

                logger.info(f"  📄 Novos documentos únicos: {len(novos)}")

            tempo_busca = time.time() - tempo_inicio_busca

            # Log summary
            logger.info("-" * 60)
            logger.info(f"⏱️ Tempo total de busca vetorial: {tempo_busca:.3f}s")
            logger.info(f"📄 Total documentos únicos: {len(all_raw_matches)}")
            logger.info("-" * 60)

            if colecao_rag.referencias:
                logger.info("📚 REFERÊNCIAS RAG CAPTURADAS:")
                logger.info(colecao_rag.resumo_auditoria())
            else:
                logger.warning("⚠️ Nenhum resultado bruto capturado para referências RAG")

            logger.info("=" * 60)

            contexto_pesquisa = "\n\n".join(all_formatted_parts) if all_formatted_parts else ""
            fontes_pesquisa = ["Base de Conhecimento Supabase"] if all_raw_matches else []
            referencias_rag = [ref.model_dump() for ref in colecao_rag.referencias]

            # Check for error messages
            if contexto_pesquisa and (
                "Busca vetorial não disponível" in contexto_pesquisa
                or "Erro na busca vetorial" in contexto_pesquisa
            ):
                logger.warning("⚠️ Busca vetorial retornou erro ou não está disponível")
                fontes_pesquisa = ["Busca Vetorial Indisponível"]
            elif all_raw_matches:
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

        # ===============================================
        # BUSCA WEB COMPLEMENTAR (sempre executada)
        # ===============================================
        try:
            from ...tools.web_search_tool import web_search_tool

            peca_str = ""
            if tipo_peca:
                peca_str = tipo_peca.value if hasattr(tipo_peca, "value") else str(tipo_peca)

            web_queries = [
                f"jurisprudência recente {disciplina} STF STJ 2024 2025",
            ]
            if tipo_questao.value == "peca" and peca_str:
                peca_label = peca_str.replace("_", " ")
                web_queries.append(f"{peca_label} {disciplina} jurisprudência STJ")
            elif tipo_questao.value == "parecer":
                web_queries.append(f"parecer jurídico {disciplina} legislação doutrina")
            else:
                web_queries.append(f"{disciplina} súmulas STF STJ aplicação prática")

            logger.info("=" * 60)
            logger.info("🌐 BUSCA WEB COMPLEMENTAR (realizar_pesquisa)")
            logger.info("=" * 60)

            web_results_parts: list[str] = []
            for idx, wq in enumerate(web_queries, 1):
                logger.info(f"📝 Web query {idx}: {wq}")
                try:
                    resultado_web = web_search_tool.invoke(wq)
                    if resultado_web and "Nenhum resultado encontrado" not in resultado_web and "não disponível" not in resultado_web:
                        web_results_parts.append(f"--- Busca Web {idx}: {wq[:60]} ---\n{resultado_web}")
                        logger.info(f"  ✅ {len(resultado_web)} chars obtidos")
                    else:
                        logger.info("  ⚠️ Sem resultados relevantes")
                except Exception as e_web:
                    logger.warning(f"  ❌ Erro na busca web: {e_web}")

            if web_results_parts:
                contexto_pesquisa += "\n\n=== BUSCA WEB COMPLEMENTAR ===\n" + "\n\n".join(web_results_parts)
                if "Busca Web (Serper)" not in fontes_pesquisa:
                    fontes_pesquisa.append("Busca Web (Serper)")
                logger.info(f"✅ Busca web adicionou {sum(len(p) for p in web_results_parts)} chars ao contexto")

            logger.info("=" * 60)

        except Exception as e:
            logger.warning(f"⚠️ Busca web complementar falhou: {e}")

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


def _construir_query_otimizada(disciplina: str, tipo_questao: str, tipo_peca=None) -> list[str]:
    """
    Build multiple queries aligned with the vectorized summary format:
    [Área do Direito] - [Tema central] - [Contexto de uso/aplicação]

    Returns a list of queries (2 per question type) that read like
    descriptive case summaries, matching the embedding space.
    """
    peca_str = ""
    if tipo_peca:
        peca_str = tipo_peca.value if hasattr(tipo_peca, "value") else str(tipo_peca)

    _PECA_LABELS: dict[str, str] = {
        "agravo_instrumento": "Agravo de Instrumento",
        "apelacao": "Apelação",
        "contestacao": "Contestação",
        "peticao_inicial": "Petição Inicial",
        "recurso_especial": "Recurso Especial",
        "recurso_extraordinario": "Recurso Extraordinário",
    }
    peca_label = _PECA_LABELS.get(peca_str, peca_str.replace("_", " ").title())

    if tipo_questao == "peca":
        return [
            f"{disciplina} - {peca_label} - Requisitos de cabimento e fundamentação processual para {peca_label.lower()} em {disciplina}",
            f"{disciplina} - Jurisprudência recente - Decisões do STJ e STF sobre {peca_label.lower()} e tutela provisória",
        ]
    elif tipo_questao == "parecer":
        return [
            f"{disciplina} - Análise consultiva - Parecer jurídico com embasamento em legislação e doutrina de {disciplina}",
            f"{disciplina} - Legislação e princípios - Dispositivos legais e princípios aplicáveis em {disciplina}",
        ]
    else:
        return [
            f"{disciplina} - Jurisprudência consolidada - Decisões recentes e súmulas aplicáveis em {disciplina}",
            f"{disciplina} - Institutos jurídicos - Aplicação prática de institutos e conceitos fundamentais de {disciplina}",
        ]