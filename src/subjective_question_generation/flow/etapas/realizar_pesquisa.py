"""
Etapa: Realizar Pesquisa

Coleta informações contextuais para apoiar a geração de questões.
Inclui logs detalhados das queries e resultados da busca vetorial.
"""

import time

from loguru import logger

from ...models.schemas import FlowState

_MARCAS_DE_ERRO_DA_FERRAMENTA = (
    "Erro na busca vetorial",
    "Busca vetorial não disponível",
)


def _e_erro_da_ferramenta(texto: str) -> bool:
    return bool(texto) and any(m in texto for m in _MARCAS_DE_ERRO_DA_FERRAMENTA)


def _resumir_erro_da_ferramenta(contexto: str) -> str:
    """
    Extrai a linha de erro que a SupabaseVectorTool embutiu no texto.

    Ela devolve mensagens longas, às vezes com o payload inteiro do provedor.
    Para o registro de degradação basta a primeira linha que descreve a falha.
    """
    for linha in contexto.splitlines():
        if "Erro na busca vetorial" in linha or "Busca vetorial não disponível" in linha:
            return linha.strip()[:300]
    return "busca vetorial indisponível (motivo não identificado na resposta da ferramenta)"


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
            from ...tools.supabase_vector_tool import (
                METADATA_DISCIPLINE_KEY,
                SupabaseVectorTool,
                normalizar_disciplina,
            )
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

            # Filtro por matéria.
            #
            # A chave era `area_direito`, que pertence à tabela
            # `legal_documents`. A base que a RPC consulta é `documents`, que
            # grava `disciplina` em caixa de título — o filtro antigo nunca
            # casava nada. Ver METADATA_DISCIPLINE_KEY.
            filter_metadata = {
                METADATA_DISCIPLINE_KEY: normalizar_disciplina(disciplina)
            }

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

                # A ferramenta não levanta: ela devolve a falha embutida na
                # string de resultado. E como a string só é preservada quando
                # há documento novo (ver `if novos` abaixo), uma falha total
                # descartava a própria mensagem de erro — foi assim que a
                # busca vetorial ficou fora do ar sem que nada registrasse.
                if _e_erro_da_ferramenta(resultado_busca):
                    motivo = _resumir_erro_da_ferramenta(resultado_busca)
                    logger.error(f"  ❌ Busca vetorial falhou: {motivo}")
                    state.fontes_com_falha[f"busca_vetorial[{idx}]"] = motivo
                    continue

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

            # A SupabaseVectorTool NÃO levanta: ela devolve a falha embutida
            # numa string. É o modo de falha mais comum (chave de embedding sem
            # crédito, Supabase fora, RPC ausente) e, justamente por não
            # levantar, não passa por nenhum `except` — então precisa ser
            # detectado e registrado aqui, ou a degradação vira silêncio.
            if contexto_pesquisa and (
                "Busca vetorial não disponível" in contexto_pesquisa
                or "Erro na busca vetorial" in contexto_pesquisa
            ):
                logger.warning("⚠️ Busca vetorial retornou erro ou não está disponível")
                fontes_pesquisa = ["Busca Vetorial Indisponível"]
                state.fontes_com_falha["busca_vetorial"] = _resumir_erro_da_ferramenta(contexto_pesquisa)
            elif all_raw_matches:
                logger.info("✅ Busca vetorial concluída com sucesso")

        except Exception as e:
            # Este é o tratamento que de fato dispara quando a busca vetorial
            # falha — o `except` externo é praticamente inalcançável. Por isso
            # é aqui que a degradação precisa ficar registrada.
            logger.warning(f"⚠️ Falha ao usar SupabaseVectorTool: {e}")
            logger.info("ℹ️ Seguindo em modo degradado, sem base vetorial.")

            state.fontes_com_falha["busca_vetorial"] = f"{type(e).__name__}: {e}"

            # O fallback anterior listava "Legislação aplicável / Jurisprudência
            # recente / Doutrina consolidada", que o modelo lê como convite a
            # preencher de memória — exatamente o que produz citação inventada.
            # O retorno certo é uma instrução de escopo.
            contexto_pesquisa = (
                f"⚠️ A BUSCA VETORIAL FALHOU NESTA EXECUÇÃO ({type(e).__name__}).\n"
                f"Nenhum material foi recuperado sobre {disciplina}.\n\n"
                "INSTRUÇÕES:\n"
                "1. NÃO cite acórdão, súmula, informativo ou número de processo.\n"
                "2. NÃO invente número de artigo ou de lei.\n"
                "3. Trate os pontos pela regra geral da disciplina, sem atribuir "
                "a fonte específica o que não foi recuperado."
            )
            fontes_pesquisa = ["Busca Vetorial Indisponível"]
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
                    state.fontes_com_falha[f"busca_web[{idx}]"] = f"{type(e_web).__name__}: {e_web}"

            if web_results_parts:
                contexto_pesquisa += "\n\n=== BUSCA WEB COMPLEMENTAR ===\n" + "\n\n".join(web_results_parts)
                if "Busca Web (Serper)" not in fontes_pesquisa:
                    fontes_pesquisa.append("Busca Web (Serper)")
                logger.info(f"✅ Busca web adicionou {sum(len(p) for p in web_results_parts)} chars ao contexto")

            logger.info("=" * 60)

        except Exception as e:
            logger.warning(f"⚠️ Busca web complementar falhou: {e}")
            state.fontes_com_falha["busca_web"] = f"{type(e).__name__}: {e}"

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
        # NÃO re-levantar.
        #
        # Esta etapa é pesquisa de contexto, não produção de conteúdo: uma
        # falha aqui degrada a qualidade, não impede a geração. Derrubar o
        # fluxo inteiro por instabilidade do Supabase descarta tudo o que já
        # foi feito — e, a partir da Fase 4, descartaria também a pesquisa em
        # fonte oficial, que é paga e tem cota diária.
        #
        # O que não pode acontecer é a falha virar silêncio: ela fica
        # registrada em `fontes_com_falha`, vai para o JSON final e aparece na
        # métrica de degradação.
        logger.error(f"❌ Erro ao realizar pesquisa, seguindo em modo degradado: {e}")

        state.fontes_com_falha["pesquisa_contextual"] = f"{type(e).__name__}: {e}"

        # Contexto de fallback, nunca string vazia: vazio é lido pelo modelo
        # como licença para completar de memória.
        state.contexto_pesquisa = (
            f"⚠️ A pesquisa contextual falhou nesta execução ({type(e).__name__}).\n"
            f"Não há material recuperado sobre {state.disciplina}.\n\n"
            "INSTRUÇÕES:\n"
            "1. NÃO cite acórdão, súmula, informativo ou número de processo.\n"
            "2. NÃO invente número de artigo ou de lei.\n"
            "3. Trate os pontos pela regra geral da disciplina, sem atribuir a "
            "fonte específica o que não foi recuperado."
        )
        state.fontes_pesquisa = ["Pesquisa Indisponível"]
        state.referencias_rag = []
        state.current_step = "research_failed"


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