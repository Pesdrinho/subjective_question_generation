"""
Ferramenta de busca web para pesquisa de informações jurídicas,
adaptada para ser compatível com LangChain e LangGraph.
"""

import os
import json
import requests
from typing import List, Dict

# MUDANÇA: Importando o decorador 'tool' da LangChain
from langchain_core.tools import tool

# MUDANÇA: As funções auxiliares agora são funções normais no módulo, não métodos de uma classe.

def _calculate_relevance(url: str) -> str:
    """Calcula relevância baseada na fonte da URL."""
    if not isinstance(url, str):
        return "☆☆☆☆☆ (URL inválida)"
        
    if "stf.jus.br" in url:
        return "★★★★★ (STF - Supremo Tribunal Federal)"
    elif "stj.jus.br" in url:
        return "★★★★☆ (STJ - Superior Tribunal de Justiça)"
    elif "tst.jus.br" in url:
        return "★★★★☆ (TST - Tribunal Superior do Trabalho)"
    elif "planalto.gov.br" in url:
        return "★★★★☆ (Presidência da República)"
    elif any(domain in url for domain in ["senado.leg.br", "camara.leg.br"]):
        return "★★★☆☆ (Poder Legislativo)"
    else:
        return "★★☆☆☆ (Fonte Externa)"

def _format_results(results: List[Dict], query: str) -> str:
    """Formata os resultados da busca em uma string legível."""
    if not results:
        return f"Nenhum resultado encontrado para a busca: '{query}'"
    
    formatted = f"=== RESULTADOS DA BUSCA: {query} ===\n\n"
    
    for i, result in enumerate(results[:5], 1):
        title = result.get("title", "Sem título")
        url = result.get("link", "")
        snippet = result.get("snippet", "Sem resumo disponível.")
        relevance = _calculate_relevance(url)
        
        formatted += f"{i}. **{title}**\n"
        formatted += f"   URL: {url}\n"
        formatted += f"   Relevância: {relevance}\n"
        formatted += f"   Resumo: {snippet}\n\n"
        
    return formatted

def _enhance_legal_query(query: str) -> str:
    """Enriquece a query com termos jurídicos e filtros de site para maior precisão."""
    # Adicionar filtro para fontes confiáveis
    site_filter = " (site:stf.jus.br OR site:stj.jus.br OR site:planalto.gov.br OR site:tst.jus.br OR site:conjur.com.br)"
    
    # Evitar adicionar o filtro se a query já for específica
    if "site:" in query:
        return query
        
    return query + site_filter

def _search_with_serper(query: str, api_key: str) -> List[Dict]:
    """Executa a busca real usando a API do Serper."""
    url = "https://google.serper.dev/search"
    enhanced_query = _enhance_legal_query(query)
    
    payload = json.dumps({
        "q": enhanced_query,
        "num": 5, # Limita a 5 resultados para ser conciso
        "hl": "pt-br",
        "gl": "br"
    })
    headers = {
        'X-API-KEY': api_key,
        'Content-Type': 'application/json'
    }
    
    response = requests.post(url, headers=headers, data=payload)
    response.raise_for_status() # Lança um erro para respostas HTTP > 400
    data = response.json()
    return data.get("organic", [])


# MUDANÇA PRINCIPAL: Transformando a classe em uma única função com o decorador @tool
@tool
def web_search_tool(query: str) -> str:
    """Ferramenta de busca web especializada em conteúdo jurídico.
    Utilize para encontrar:
    - Legislação atual e atualizações
    - Jurisprudência de tribunais superiores
    - Doutrina jurídica especializada
    - Comentários e análises jurídicas
    
    Formato da consulta: Descreva o tema jurídico que deseja pesquisar.
    Exemplo: "jurisprudência STF sobre direito ao esquecimento"
    """
    # Validação de input (simplificada, pois o framework já ajuda)
    if not query or not isinstance(query, str) or len(query.strip()) < 3:
        return f"Erro: Consulta de busca inválida ou muito curta. Forneça um texto com pelo menos 3 caracteres. Query recebida: '{query}'"
    
    search_query = query.strip()
    api_key = os.getenv("SERPER_API_KEY")

    # Lógica para chave de API ausente
    if not api_key:
        return (
            "Busca web não disponível - A chave SERPER_API_KEY não foi configurada no ambiente.\n"
            f"A busca simulada seria para: '{search_query}'"
        )
    
    # Execução da busca
    try:
        search_results = _search_with_serper(search_query, api_key)
        return _format_results(search_results, search_query)
    except Exception as e:
        return f"Ocorreu um erro ao executar a busca web para '{search_query}': {str(e)}"