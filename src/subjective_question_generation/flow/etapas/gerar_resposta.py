"""
Etapa: Gerar Resposta

Gera padrão de resposta baseado no texto de apoio e perguntas.
Inclui busca web complementar e guardrails para evitar respostas genéricas.
"""

from loguru import logger

from ...models.schemas import FlowState
from ...utils.llms import gemini_flash
from ...utils.prompt_templates import formatar_prompt_com_validacao
from ...utils.uso_tokens import invocar_com_medicao
from .realizar_busca_web import enriquecer_contexto_para_resposta


def _verificar_resposta_generica(resposta: str) -> bool:
    """
    Verifica se a resposta gerada é genérica ou evasiva.
    
    Args:
        resposta: Texto da resposta gerada
        
    Returns:
        True se a resposta for genérica/evasiva, False se for adequada
    """
    if not resposta:
        return True
    
    # Indicadores de resposta genérica/evasiva
    indicadores_evasivos = [
        "não há informação específica",
        "a base de conhecimento consultada não",
        "não consta referência",
        "não há informações disponíveis",
        "não foi possível identificar",
        "sem relação direta com os temas",
        "não apresenta elementos pertinentes",
        "impossibilitando análise aprofundada",
        "não contém informação suficiente",
        "base de conhecimento consultada não apresenta",
        "não é possível afirmar viabilidade"
    ]
    
    resposta_lower = resposta.lower()
    
    # Contar ocorrências de indicadores evasivos
    ocorrencias = sum(1 for ind in indicadores_evasivos if ind.lower() in resposta_lower)
    
    # Se houver mais de 2 indicadores evasivos, a resposta é provavelmente genérica
    if ocorrencias >= 2:
        logger.warning(f"⚠️ Resposta possivelmente genérica: {ocorrencias} indicadores evasivos encontrados")
        return True
    
    return False


def gerar_resposta(state: FlowState, log_results: bool = True) -> None:
    """
    Gera padrão de resposta baseado nas questões geradas e contexto.
    
    Inclui:
    - Busca web complementar quando necessário
    - Guardrails contra respostas genéricas
    - Retry com contexto enriquecido se necessário
    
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
        contexto_original = state.contexto_pesquisa or ""
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            logger.info(f"  📚 Disciplina: {disciplina}")
            logger.info(f"  📝 Texto apoio: {len(texto_apoio)} chars")
            logger.info(f"  ❓ Perguntas: {len(perguntas)} itens")
            logger.info(f"  📊 Número perguntas: {numero_perguntas}")
            logger.info(f"  📊 Número quesitos variáveis: {numero_quesitos_variaveis}")
            logger.info(f"  🔍 Contexto original: {len(contexto_original)} chars")
        
        # Verificar se temos o prompt necessário
        if "gerar_padrao_resposta" not in templates:
            raise ValueError("Prompt para geração de padrão de resposta não encontrado")
        
        # ===============================================
        # BUSCA WEB COMPLEMENTAR
        # ===============================================
        contexto_enriquecido = enriquecer_contexto_para_resposta(
            perguntas=perguntas,
            disciplina=disciplina,
            contexto_vetorial=contexto_original,
            texto_apoio=texto_apoio
        )
        
        if len(contexto_enriquecido) > len(contexto_original):
            logger.info(f"✅ Contexto enriquecido: {len(contexto_original)} -> {len(contexto_enriquecido)} chars")
        
        # Construir contexto das perguntas
        perguntas_texto = "\n".join([f"{i+1}. {p}" for i, p in enumerate(perguntas)])
        
        # ===============================================
        # GERAR PADRÃO DE RESPOSTA
        # ===============================================
        if log_results:
            logger.info("📋 Gerando padrão de resposta...")
        
        # Usar PromptTemplate direto do state
        template_resposta = templates["gerar_padrao_resposta"]
        variaveis_resposta = {
            "disciplina": disciplina,
            "texto_apoio": texto_apoio,
            "perguntas": perguntas_texto,
            "numero_perguntas": numero_perguntas,
            "numero_quesitos_variaveis": numero_quesitos_variaveis,
            "contexto_pesquisa": contexto_enriquecido if contexto_enriquecido else "Nenhum contexto adicional disponível."
        }
        prompt_resposta = formatar_prompt_com_validacao(
            template_resposta,
            variaveis_resposta,
            "gerar_padrao_resposta"
        )
        
        resultado_resposta = invocar_com_medicao(gemini_flash, prompt_resposta, "gerar_resposta")
        padrao_resposta = resultado_resposta.content.strip()
        
        # ===============================================
        # VERIFICAR QUALIDADE DA RESPOSTA
        # ===============================================
        if _verificar_resposta_generica(padrao_resposta):
            logger.warning("⚠️ Resposta detectada como genérica. Aplicando guardrail de regeneração...")
            
            # Adicionar instrução adicional ao prompt para forçar uso do conhecimento do modelo
            prompt_reforco = prompt_resposta + """

⚠️ INSTRUÇÃO CRÍTICA ADICIONAL:
A resposta anterior foi detectada como genérica ou evasiva. 
Você DEVE gerar uma resposta COMPLETA E SUBSTANTIVA aplicando o direito positivo brasileiro.
NÃO se limite à base de conhecimento - utilize seu conhecimento jurídico para:
1. Citar os artigos relevantes do Código Civil, Constituição ou legislação específica
2. Aplicar princípios gerais do direito quando necessário
3. Referenciar jurisprudência consolidada dos tribunais superiores (STF/STJ)
4. Fornecer análise técnica detalhada de TODOS os pontos da pergunta

Gere a resposta completa agora, com fundamentação jurídica substancial."""

            resultado_retry = invocar_com_medicao(gemini_flash, prompt_reforco, "gerar_resposta:retry")
            padrao_resposta_retry = resultado_retry.content.strip()
            
            # Verificar se a nova resposta é melhor
            if len(padrao_resposta_retry) > len(padrao_resposta) * 1.2:
                logger.info("✅ Resposta regenerada com mais conteúdo")
                padrao_resposta = padrao_resposta_retry
            elif not _verificar_resposta_generica(padrao_resposta_retry):
                logger.info("✅ Resposta regenerada passou na verificação de qualidade")
                padrao_resposta = padrao_resposta_retry
            else:
                logger.warning("⚠️ Resposta regenerada ainda não é ideal, mantendo a melhor versão")
                # Manter a mais longa entre as duas
                if len(padrao_resposta_retry) > len(padrao_resposta):
                    padrao_resposta = padrao_resposta_retry
        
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