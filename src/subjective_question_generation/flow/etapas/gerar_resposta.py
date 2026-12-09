"""
Etapa: Gerar Resposta

Gera padrão de resposta baseado no texto de apoio e perguntas.
Inclui busca web complementar e guardrails para evitar respostas genéricas.
"""

from loguru import logger

from ...models.schemas import FlowState
from ...question_config.blocos_evidencia import bloco_para_prompt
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
            "contexto_pesquisa": contexto_enriquecido if contexto_enriquecido else "Nenhum contexto adicional disponível.",
            # Aqui o material vem SEM anti-spoiler e COM as regras de citação:
            # este é o espelho de correção, onde a tese e a identificação dos
            # julgados devem aparecer. Junto vai a legislação verificada.
            "bloco_evidencia": bloco_para_prompt("padrao_resposta", state),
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
            
            # ⚠️ Este reforço foi REESCRITO.
            #
            # A versão anterior pedia explicitamente que o modelo IGNORASSE a
            # base ("NÃO se limite à base de conhecimento - utilize seu
            # conhecimento jurídico para citar os artigos relevantes...").
            # Isso resolvia o sintoma — resposta curta e evasiva — criando a
            # doença: citação sem lastro. Conhecimento pré-treinado sobre
            # número de processo é, invariavelmente, invenção.
            #
            # Com fonte oficial no contexto, resposta evasiva deixa de ser
            # problema de prompt e passa a ser sinal de **bundle magro**. O
            # reforço certo aponta para o material, não para longe dele.
            prompt_reforco = prompt_resposta + """

⚠️ INSTRUÇÃO ADICIONAL — a resposta anterior foi evasiva.

Você TEM material suficiente no contexto acima. Use as fontes do material
pesquisado e os dispositivos verificados para desenvolver CADA ponto da pergunta.

Estruture a resposta em torno do que as fontes dizem, não em torno do que falta:
1. Parta da controvérsia tratada no material pesquisado.
2. Fundamente com os dispositivos do bloco de legislação verificada.
3. Desenvolva a análise técnica de TODOS os pontos perguntados.

NÃO invente número de processo, de artigo ou de súmula para preencher lacuna.
Se um ponto não tem lastro no material, trate-o pela regra geral da disciplina
e siga — dizer menos com lastro é melhor que dizer mais sem."""

            resultado_retry = invocar_com_medicao(gemini_flash, prompt_reforco, "gerar_resposta:retry")
            padrao_resposta_retry = resultado_retry.content.strip()
            
            # Critério de aceite: deixar de ser evasiva — NÃO ficar mais
            # longa.
            #
            # A versão anterior aceitava a nova resposta quando ela crescia
            # 20%, e podia escolher uma resposta mais longa e igualmente
            # evasiva. Comprimento não é lastro; com fonte oficial no contexto,
            # o que interessa é se a resposta parou de fugir do material.
            if not _verificar_resposta_generica(padrao_resposta_retry):
                logger.info("✅ Resposta regenerada deixou de ser evasiva")
                padrao_resposta = padrao_resposta_retry
            else:
                logger.warning(
                    "⚠️ Resposta regenerada continua evasiva — provável sinal de "
                    "bundle magro, não de prompt. Mantendo a original."
                )
        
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