"""
Etapa: Realizar Busca Web Complementar

Realiza buscas na internet para complementar a base de conhecimento
quando a busca vetorial não retorna informações suficientes.
"""

import time
from typing import List, Tuple

from loguru import logger

from ...tools.web_search_tool import web_search_tool


def _extrair_temas_da_pergunta(pergunta: str, disciplina: str) -> List[str]:
    """
    Extrai temas jurídicos relevantes da pergunta para buscas direcionadas.
    
    Args:
        pergunta: Texto da pergunta
        disciplina: Disciplina jurídica
        
    Returns:
        Lista de queries de busca otimizadas
    """
    queries = []
    
    # Query base: disciplina + palavras-chave da pergunta
    # Limitar a primeiros 100 chars da pergunta para não sobrecarregar
    pergunta_resumida = pergunta[:200] if len(pergunta) > 200 else pergunta
    
    # Query 1: Foco em jurisprudência
    queries.append(f"jurisprudência {disciplina} {pergunta_resumida[:100]}")
    
    # Query 2: Foco em legislação
    queries.append(f"legislação código {disciplina} {pergunta_resumida[:80]}")
    
    # Query 3: Foco em doutrina/análise
    queries.append(f"doutrina análise jurídica {disciplina} {pergunta_resumida[:80]}")
    
    return queries


def _avaliar_qualidade_contexto(contexto: str) -> Tuple[bool, str]:
    """
    Avalia se o contexto da busca vetorial é suficiente para gerar uma resposta completa.
    
    Args:
        contexto: Texto do contexto retornado pela busca vetorial
        
    Returns:
        Tupla (é_suficiente, motivo)
    """
    if not contexto:
        return False, "Contexto vazio"
    
    # Critérios de avaliação
    tamanho_minimo = 500  # Pelo menos 500 caracteres
    
    # Indicadores de conteúdo insuficiente
    indicadores_problematicos = [
        "Busca vetorial não disponível",
        "Erro na busca vetorial",
        "Nenhum resultado encontrado",
        "Busca Vetorial Indisponível",
        "Fallback Manual",
        "não há informação específica"
    ]
    
    # Verificar tamanho mínimo
    if len(contexto) < tamanho_minimo:
        return False, f"Contexto muito curto ({len(contexto)} chars < {tamanho_minimo})"
    
    # Verificar indicadores problemáticos
    contexto_lower = contexto.lower()
    for indicador in indicadores_problematicos:
        if indicador.lower() in contexto_lower:
            return False, f"Indicador problemático encontrado: '{indicador}'"
    
    # Verificar se há conteúdo jurídico relevante (presença de termos jurídicos)
    termos_juridicos = ["art.", "artigo", "lei", "jurisprudência", "súmula", 
                        "stf", "stj", "código", "constituição", "dispositivo",
                        "precedente", "decisão", "acórdão", "tribunal"]
    
    termos_encontrados = sum(1 for termo in termos_juridicos if termo in contexto_lower)
    
    if termos_encontrados < 3:
        return False, f"Poucos termos jurídicos relevantes ({termos_encontrados} < 3)"
    
    return True, "Contexto adequado"


def realizar_busca_web_complementar(
    perguntas: List[str],
    disciplina: str,
    contexto_vetorial: str,
    max_queries: int = 3
) -> Tuple[str, List[str]]:
    """
    Realiza buscas web complementares para enriquecer o contexto.
    
    Args:
        perguntas: Lista de perguntas a serem respondidas
        disciplina: Disciplina jurídica
        contexto_vetorial: Contexto já obtido da busca vetorial
        max_queries: Número máximo de queries a executar
        
    Returns:
        Tupla (contexto_complementar, fontes_utilizadas)
    """
    logger.info("=" * 60)
    logger.info("🌐 BUSCA WEB COMPLEMENTAR")
    logger.info("=" * 60)
    
    # Avaliar qualidade do contexto vetorial
    contexto_suficiente, motivo = _avaliar_qualidade_contexto(contexto_vetorial)
    
    if contexto_suficiente:
        logger.info(f"✅ Contexto vetorial suficiente: {motivo}")
        logger.info("ℹ️ Busca web complementar não é necessária")
        return "", []
    
    logger.warning(f"⚠️ Contexto vetorial insuficiente: {motivo}")
    logger.info("🔍 Iniciando busca web complementar...")
    
    # Preparar queries baseadas nas perguntas
    todas_queries = []
    for pergunta in perguntas:
        queries = _extrair_temas_da_pergunta(pergunta, disciplina)
        todas_queries.extend(queries)
    
    # Limitar número de queries
    queries_executar = todas_queries[:max_queries]
    
    resultados_web = []
    fontes = []
    
    tempo_inicio = time.time()
    
    for i, query in enumerate(queries_executar, 1):
        logger.info(f"📝 Query {i}/{len(queries_executar)}: {query[:80]}...")
        
        try:
            resultado = web_search_tool.invoke(query)
            
            if resultado and "Nenhum resultado encontrado" not in resultado:
                resultados_web.append(f"\n--- Busca Web {i}: {query[:50]}... ---\n{resultado}")
                fontes.append(f"Web Search: {query[:50]}...")
                logger.info(f"  ✅ {len(resultado)} caracteres obtidos")
            else:
                logger.info("  ⚠️ Sem resultados relevantes")
                
        except Exception as e:
            logger.warning(f"  ❌ Erro na busca: {e}")
    
    tempo_total = time.time() - tempo_inicio
    
    # Compilar contexto complementar
    if resultados_web:
        contexto_complementar = "\n\n=== CONTEXTO COMPLEMENTAR (BUSCA WEB) ===\n"
        contexto_complementar += "\n".join(resultados_web)
        
        logger.info("-" * 60)
        logger.info(f"✅ Busca web concluída em {tempo_total:.2f}s")
        logger.info(f"📊 {len(resultados_web)} resultados obtidos")
        logger.info(f"📝 {len(contexto_complementar)} caracteres no contexto complementar")
        logger.info("=" * 60)
        
        return contexto_complementar, fontes
    else:
        logger.warning("⚠️ Nenhum resultado web relevante encontrado")
        logger.info("=" * 60)
        return "", []


def enriquecer_contexto_para_resposta(
    perguntas: List[str],
    disciplina: str,
    contexto_vetorial: str,
    texto_apoio: str
) -> str:
    """
    Função principal para enriquecer o contexto antes da geração da resposta.
    
    Args:
        perguntas: Lista de perguntas
        disciplina: Disciplina jurídica
        contexto_vetorial: Contexto da busca vetorial
        texto_apoio: Texto de apoio da questão
        
    Returns:
        Contexto enriquecido para uso na geração da resposta
    """
    # Realizar busca web complementar.
    # As fontes são descartadas de propósito aqui: esta função só devolve texto,
    # e o rastro das fontes web fica em state.fontes_pesquisa, preenchido por
    # realizar_pesquisa.
    contexto_web, _fontes_web = realizar_busca_web_complementar(
        perguntas=perguntas,
        disciplina=disciplina,
        contexto_vetorial=contexto_vetorial,
        max_queries=3
    )
    
    # Montar contexto final enriquecido
    contexto_final = contexto_vetorial or ""
    
    if contexto_web:
        contexto_final += "\n\n" + contexto_web
        logger.info(f"📊 Contexto enriquecido: {len(contexto_final)} caracteres total")
    
    return contexto_final
