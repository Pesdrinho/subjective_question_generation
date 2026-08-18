"""
Etapa: Formatar Questão

Formata a questão jurídica final usando o formatador determinístico.
"""

import time

from loguru import logger

from ...models.schemas import FlowState
from ...utils.formatador_deterministico import formatar_questao_juridica_deterministicamente


def _montar_auditoria(state) -> dict | None:
    """
    Projeta o rastro das fontes oficiais na saída.

    Guarda a **identificação verificável**, não o texto: o inteiro teor já
    está no material consultado, e duplicá-lo aqui infla a saída sem
    acrescentar rastreabilidade.

    Devolve `None` quando nada foi consultado — ausência de dado precisa ser
    distinguível de "consultado e não havia nada".
    """
    legislacao = list(getattr(state, "legislacao_consultada", None) or [])
    falhas = dict(getattr(state, "fontes_com_falha", None) or {})
    evidencia = getattr(state, "resumo_evidencia", None)
    validacao = getattr(state, "auditoria_validacao", None)

    if not legislacao and not falhas and not evidencia and not validacao:
        return None

    bloco: dict = {
        "fontes_juridicas": {
            "legislacao": [
                {
                    "norma": d.get("norma"),
                    "artigo": d.get("artigo"),
                    "norma_encontrada": d.get("norma_encontrada"),
                    "situacao": d.get("situacao"),
                    "revogado": d.get("revogado"),
                    "urn": d.get("urn"),
                    "url_texto": d.get("url_texto"),
                    "texto_obtido": d.get("texto_obtido", False),
                }
                for d in legislacao
            ],
            "dispositivos_revogados": list(state.dispositivos_revogados),
        },
        # Quatro estados nunca colapsados: consultada e produziu, consultada e
        # vazia, falhou, pulada. Um relatório que os funde mente sobre a saúde
        # do sistema.
        "degradacao": {"fontes_com_falha": falhas},
    }

    if evidencia:
        # O bundle congelado: identificação verificável da âncora, política,
        # lastro e readiness. Sem este bloco o trabalho de pesquisa fica preso
        # no estado e não há como medir se ele chegou à questão — que é
        # exatamente a métrica que decide o projeto.
        bloco["evidencia"] = evidencia
        bloco["consulta_jurisprudencia"] = getattr(state, "consulta_jurisprudencia", None)
        # A âncora **renderizada**, pronta para o prompt.
        #
        # ⚠️ Nome deliberadamente honesto: até a fase de injeção, ela é
        # renderizada e NÃO chega a prompt nenhum. Chamá-la de "enviada ao
        # prompt" hoje seria mentira — e é exatamente essa confusão que fez o
        # serviço oral acreditar por semanas que a pesquisa estava integrada.
        bloco["ancora_renderizada"] = getattr(state, "material_ancora", "") or None

    if validacao:
        # Os gates, e os dois blocos que o harness lê. As chaves `citacoes` e
        # `escopo_documental` estão no topo, e não aninhadas sob `validacao`,
        # porque é onde `harness_baseline` as procura desde a F0.5 — mover o
        # nome faz a métrica voltar a `None` sem nenhum erro visível.
        bloco["gates"] = validacao.get("gates")
        if validacao.get("citacoes"):
            bloco["citacoes"] = validacao["citacoes"]
        if validacao.get("escopo_documental"):
            bloco["escopo_documental"] = validacao["escopo_documental"]
        if validacao.get("erro"):
            bloco["validacao_erro"] = validacao["erro"]

    return bloco


def formatar_questao(state: FlowState, log_results: bool = True) -> None:
    """
    Formata a questão jurídica final usando todas as informações coletadas.
    
    Args:
        state: Estado do fluxo LangGraph
        log_results: Se deve fazer log dos resultados
    """
    
    if log_results:
        logger.info("🔄 ETAPA: Formatar Questão")
    
    try:
        # Coletar todas as informações do state
        disciplina = state.disciplina
        tipo_questao = state.tipo_questao
        texto_apoio = state.texto_apoio
        perguntas = state.perguntas
        padrao_resposta = state.padrao_resposta
        quesitos_variaveis = state.quesitos_variaveis
        quesitos_fixos_config = state.quesitos_fixos_config
        referencias_rag = getattr(state, 'referencias_rag', None) or []
        
        if log_results:
            logger.info("✅ ENTRADA - DADOS COLETADOS DO STATE:")
            logger.info(f"  📚 Disciplina: {disciplina}")
            # Corrigir acesso ao tipo_questao - verificar se é enum ou string
            if hasattr(tipo_questao, 'value'):
                logger.info(f"  📋 Tipo: {tipo_questao.value}")
            else:
                logger.info(f"  📋 Tipo: {tipo_questao}")
            logger.info(f"  📝 Texto apoio: {len(texto_apoio)} chars")
            logger.info(f"  ❓ Perguntas: {len(perguntas)}")
            logger.info(f"  📋 Padrão resposta: {len(padrao_resposta)} chars")
            logger.info(f"  📊 Quesitos variáveis: {len(quesitos_variaveis)}")
            logger.info(f"  📋 Quesitos fixos config: {len(quesitos_fixos_config)} itens")
        
        # Verificar dados obrigatórios
        if not all([disciplina, texto_apoio, perguntas, padrao_resposta]):
            raise ValueError("Dados obrigatórios faltando para formatação")
        
        # Calcular tempo de geração
        tempo_geracao = time.time() - state.tempo_inicio
        
        logger.info(f"⏱️ Tempo de geração: {tempo_geracao:.2f}s")
        logger.info("🔧 Chamando formatador determinístico...")
        
        # Chamar formatador determinístico SIMPLIFICADO
        questao_final = formatar_questao_juridica_deterministicamente(
            disciplina=disciplina,
            tipo_questao=state.tipo_questao,
            tipo_peca=state.tipo_peca,
            texto_apoio=state.texto_apoio,
            perguntas=state.perguntas,
            padrao_resposta=state.padrao_resposta,
            quesitos_variaveis=state.quesitos_variaveis,
            quesitos_fixos_config=state.quesitos_fixos_config,
            tempo_geracao=tempo_geracao,
            referencias_rag=referencias_rag,
            evidencias_auditoria=_montar_auditoria(state),
        )
        
        # Salvar questão final no estado
        state.questao_final = questao_final
        state.current_step = "question_formatted"
        
        if log_results:
            logger.info("✅ SAÍDA: Questão formatada:")
            logger.info(f"  🆔 ID: {questao_final.id_questao}")
            logger.info(f"  📚 Disciplina: {questao_final.disciplina}")
            # Corrigir acesso ao tipo_questao na questão final também
            if hasattr(questao_final.tipo_questao, 'value'):
                logger.info(f"  📋 Tipo: {questao_final.tipo_questao.value}")
            else:
                logger.info(f"  📋 Tipo: {questao_final.tipo_questao}")
            logger.info(f"  📝 Texto apoio: {len(questao_final.texto_apoio)} chars")
            logger.info(f"  ✅ Perguntas: {len(questao_final.perguntas)} itens")
            logger.info(f"  📋 Padrão resposta: {len(questao_final.padrao_resposta)} chars")
            logger.info(f"  📊 Quesitos variáveis: {len(questao_final.quesitos_especificos)} itens")
    
        
    except Exception as e:
        logger.error(f"❌ Erro ao formatar questão: {e}")
        raise 