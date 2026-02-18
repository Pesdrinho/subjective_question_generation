"""
Etapa: Gerar Quesitos

Gera quesitos variáveis de avaliação com conceitos DETERMINÍSTICOS.
Apenas os nomes dos quesitos são gerados pelo LLM.
Os conceitos (0 a 4) são fixos e padronizados para garantir consistência.
"""

from loguru import logger
import json
import re

from ...models.schemas import FlowState, QuesitosVariaveisResponse
from ...utils.llms import gemini_flash
from ...utils.prompt_templates import formatar_prompt_com_validacao


# ============================================================================
# CONCEITOS FIXOS DETERMINÍSTICOS
# ============================================================================
# Estes conceitos são padronizados e aplicáveis a qualquer quesito variável.
# Apenas o nome do quesito é determinado pelo LLM baseado no conteúdo da resposta.

CONCEITOS_PADRAO = {
    "conceito_0": "O candidato não abordou ou abordou de forma completamente equivocada o aspecto avaliado, demonstrando desconhecimento total do tema.",
    "conceito_1": "O candidato abordou o aspecto de forma superficial ou com erros significativos, demonstrando conhecimento insuficiente.",
    "conceito_2": "O candidato abordou o aspecto de forma parcialmente correta, com algumas imprecisões ou omissões relevantes.",
    "conceito_3": "O candidato abordou o aspecto de forma correta e adequada, com pequenas imprecisões que não comprometem a resposta.",
    "conceito_4": "O candidato abordou o aspecto de forma completa, precisa e bem fundamentada, demonstrando excelente domínio do tema."
}


# ============================================================================
# PROMPT SIMPLIFICADO PARA GERAÇÃO APENAS DOS NOMES
# ============================================================================

PROMPT_GERAR_NOMES_QUESITOS = """Você é um especialista em elaboração de critérios de avaliação para questões jurídicas de concurso público.

Analise o PADRÃO DE RESPOSTA abaixo e identifique os {numero_quesitos} aspectos técnicos mais importantes que devem ser avaliados.

**PADRÃO DE RESPOSTA:**
{padrao_resposta}

**TAREFA:**
Liste EXATAMENTE {numero_quesitos} nomes de quesitos de avaliação.

**REGRAS:**
1. Cada nome deve ser curto (2-4 palavras)
2. Cada nome deve representar um aspecto técnico específico avaliável
3. Os nomes devem ser distintos entre si
4. Foque nos aspectos jurídicos mais relevantes da resposta

**FORMATO DE RESPOSTA:**
Retorne APENAS um JSON no seguinte formato:
{{
  "nomes_quesitos": [
    "Nome do Primeiro Quesito",
    "Nome do Segundo Quesito"
  ]
}}

**IMPORTANTE:** Retorne APENAS o JSON, sem nenhum texto adicional."""


def gerar_quesitos(state: FlowState, log_results: bool = True) -> None:
    """
    Gera quesitos variáveis de avaliação com conceitos DETERMINÍSTICOS.
    
    O LLM gera apenas os NOMES dos quesitos.
    Os conceitos (0-4) são fixos e padronizados.
    
    Args:
        state: Estado do fluxo LangGraph
        log_results: Se deve fazer log dos resultados
    """
    
    if log_results:
        logger.info("🔄 ETAPA: Gerar Quesitos (DETERMINÍSTICO)")
    
    try:
        # Obter dados necessários do state
        disciplina = state.disciplina
        padrao_resposta = state.padrao_resposta
        numero_quesitos_variaveis = state.numero_quesitos_variaveis
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            logger.info(f"  📚 Disciplina: {disciplina}")
            logger.info(f"  📋 Padrão resposta: {len(padrao_resposta)} chars")
            logger.info(f"  📊 Número quesitos variáveis: {numero_quesitos_variaveis}")
        
        # ===============================================
        # GERAR APENAS OS NOMES VIA LLM
        # ===============================================
        if log_results:
            logger.info("📊 Gerando NOMES dos quesitos via LLM...")
        
        prompt = PROMPT_GERAR_NOMES_QUESITOS.format(
            numero_quesitos=numero_quesitos_variaveis,
            padrao_resposta=padrao_resposta[:3000]  # Limitar tamanho do contexto
        )
        
        resultado = gemini_flash.invoke(prompt)
        nomes_raw = resultado.content.strip()
        
        # Processar resposta do LLM
        nomes_quesitos = _extrair_nomes_quesitos(nomes_raw, numero_quesitos_variaveis)
        
        if log_results:
            logger.info(f"✅ Nomes extraídos: {nomes_quesitos}")
        
        # ===============================================
        # CONSTRUIR QUESITOS COM CONCEITOS FIXOS
        # ===============================================
        quesitos_variaveis = []
        
        for i, nome in enumerate(nomes_quesitos):
            quesito = {
                "quesito_variavel": nome,
                "criterios": CONCEITOS_PADRAO.copy()
            }
            quesitos_variaveis.append(quesito)
            
            if log_results:
                logger.info(f"  📋 Quesito {i+1}: {nome}")
        
        # Log dos conceitos padronizados (apenas uma vez)
        if log_results:
            logger.info("-" * 50)
            logger.info("📊 CONCEITOS PADRONIZADOS (aplicados a todos os quesitos):")
            for conceito, descricao in CONCEITOS_PADRAO.items():
                logger.info(f"  {conceito}: {descricao[:60]}...")
            logger.info("-" * 50)
        
        # Salvar no estado
        state.quesitos_variaveis = quesitos_variaveis
        state.current_step = "quesitos_generated"
        
        if log_results:
            logger.info("✅ SAÍDA: Quesitos gerados com sucesso (DETERMINÍSTICO)")
            logger.info(f"  📊 Quesitos variáveis: {len(quesitos_variaveis)} itens")
            logger.info(f"  📊 Current Step: {state.current_step}")
        
    except Exception as e:
        logger.error(f"❌ Erro ao gerar quesitos: {e}")
        import traceback
        logger.error(f"❌ Traceback: {traceback.format_exc()}")
        raise


def _extrair_nomes_quesitos(raw_response: str, expected_count: int) -> list:
    """
    Extrai os nomes dos quesitos da resposta do LLM.
    
    Args:
        raw_response: Resposta bruta do LLM
        expected_count: Número esperado de quesitos
        
    Returns:
        Lista de nomes de quesitos
    """
    try:
        # Limpar markdown
        json_str = raw_response
        if "```json" in json_str:
            json_str = json_str.split("```json")[1].split("```")[0]
        elif "```" in json_str:
            json_str = json_str.split("```")[1].split("```")[0]
        
        json_str = json_str.strip()
        
        # Tentar parse JSON
        data = json.loads(json_str)
        
        if "nomes_quesitos" in data:
            nomes = data["nomes_quesitos"]
        elif isinstance(data, list):
            nomes = data
        else:
            # Tentar extrair de qualquer chave que contenha lista
            for value in data.values():
                if isinstance(value, list):
                    nomes = value
                    break
            else:
                raise ValueError("Estrutura JSON não reconhecida")
        
        # Garantir que temos a quantidade certa
        if len(nomes) > expected_count:
            nomes = nomes[:expected_count]
        elif len(nomes) < expected_count:
            # Completar com nomes padrão
            nomes_padrao = [
                "Fundamentação Jurídica",
                "Estrutura Argumentativa",
                "Aplicação Legal",
                "Técnica Processual",
                "Coerência Lógica",
                "Precisão Terminológica",
                "Adequação Procedimental",
                "Completude da Resposta"
            ]
            while len(nomes) < expected_count:
                idx = len(nomes)
                if idx < len(nomes_padrao):
                    nomes.append(nomes_padrao[idx])
                else:
                    nomes.append(f"Quesito {idx + 1}")
        
        return nomes
        
    except Exception as e:
        logger.warning(f"⚠️ Erro ao extrair nomes: {e}")
        logger.warning(f"⚠️ Resposta raw: {raw_response[:500]}...")
        
        # Fallback com nomes padrão
        nomes_fallback = [
            "Fundamentação Jurídica",
            "Estrutura Argumentativa", 
            "Aplicação Legal",
            "Técnica Processual",
            "Coerência Lógica",
            "Precisão Terminológica",
            "Adequação Procedimental",
            "Completude da Resposta"
        ]
        return nomes_fallback[:expected_count]