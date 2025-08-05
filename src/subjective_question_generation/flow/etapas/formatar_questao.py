"""
Etapa: Formatar Questão

Formata a questão final usando todas as informações coletadas no fluxo.
"""

from loguru import logger

from ...models.schemas import FlowState, QuestaoJuridica
from ...utils.formatador_deterministico import formatar_questao_juridica_deterministicamente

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
        tipo_peca = getattr(state, 'tipo_peca', None)
        execution_id = getattr(state, 'execution_id', 'unknown')
        tempo_inicio = getattr(state, 'tempo_inicio', 0)
        texto_apoio = state.texto_apoio
        tipo_texto_apoio = getattr(state, 'tipo_texto_apoio', 'caso_juridico')
        perguntas = state.perguntas
        padrao_resposta = state.padrao_resposta
        quesitos_variaveis = state.quesitos_variaveis
        quesitos_fixos_config = state.quesitos_fixos_config
        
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
        import time
        tempo_atual = time.time()
        tempo_geracao = tempo_atual - tempo_inicio if tempo_inicio else 0
        
        if log_results:
            logger.info(f"⏱️ Tempo de geração: {tempo_geracao:.2f}s")
            logger.info("🔧 Chamando formatador determinístico SIMPLIFICADO...")
        
        # USAR FORMATADOR DETERMINÍSTICO SIMPLIFICADO
        from ...models.schemas import QuestionCrewOutput, AnswerCrewOutput
        
        # Criar objetos compatíveis com o formatador existente
        question_output = QuestionCrewOutput(
            disciplina=disciplina,
            texto_apoio=texto_apoio,
            tipo_texto_apoio=tipo_texto_apoio,
            perguntas=perguntas
        )
        
        answer_output = AnswerCrewOutput(
            padrao_resposta=padrao_resposta
        )
        
        questao_final = formatar_questao_juridica_deterministicamente(
            disciplina=disciplina,
            tipo_questao=tipo_questao,
            question_output=question_output,
            answer_output=answer_output,
            quesitos_variaveis=quesitos_variaveis,
            tempo_geracao=tempo_geracao,
            tipo_peca=tipo_peca,
            quesitos_fixos_config=quesitos_fixos_config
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