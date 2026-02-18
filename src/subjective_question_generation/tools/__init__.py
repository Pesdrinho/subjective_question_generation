"""
Ferramentas modulares para o sistema de geração de questões jurídicas.

Este módulo centraliza todas as ferramentas customizadas,
com tratamento robusto de dependências opcionais.

VERSÃO 2.0 - Ferramentas atualizadas para LangChain 0.3.x
"""

# ============================================================================
# IMPORTAÇÕES COM TRATAMENTO DE ERRO
# ============================================================================

# SupabaseVectorTool - Ferramenta principal de RAG
try:
    from .supabase_vector_tool import SupabaseVectorTool, supabase_vector_tool
    SUPABASE_AVAILABLE = True
except Exception as e:
    print(f"⚠️ SupabaseVectorTool não disponível: {e}")
    SupabaseVectorTool = None
    supabase_vector_tool = None
    SUPABASE_AVAILABLE = False

# WebSearchTool - Busca web (opcional)
try:
    from .web_search_tool import web_search_tool
    WEB_SEARCH_AVAILABLE = True
except Exception as e:
    print(f"⚠️ WebSearchTool não disponível: {e}")
    web_search_tool = None
    WEB_SEARCH_AVAILABLE = False

# ============================================================================
# EXPORTS
# ============================================================================

__all__ = []

if SUPABASE_AVAILABLE:
    __all__.extend(["SupabaseVectorTool", "supabase_vector_tool"])
    
if WEB_SEARCH_AVAILABLE:
    __all__.append("web_search_tool")

# ============================================================================
# STATUS DAS FERRAMENTAS
# ============================================================================

TOOLS_STATUS = {
    "SupabaseVectorTool": SUPABASE_AVAILABLE,
    "WebSearchTool": WEB_SEARCH_AVAILABLE,
}

def get_available_tools():
    """
    Retorna lista de ferramentas disponíveis.
    
    Returns:
        Lista de ferramentas disponíveis
    """
    available = []
    
    if SupabaseVectorTool:
        available.append(SupabaseVectorTool)
    if web_search_tool:
        available.append(web_search_tool)
    
    return available

def get_tools_status():
    """
    Retorna status de disponibilidade das ferramentas.
    
    Returns:
        Dicionário com status de cada ferramenta
    """
    return TOOLS_STATUS.copy()

def print_tools_status():
    """Imprime status de disponibilidade das ferramentas."""
    print("\n📋 STATUS DAS FERRAMENTAS:")
    for tool, available in TOOLS_STATUS.items():
        status = "✅ Disponível" if available else "❌ Não disponível"
        print(f"  {tool}: {status}")
    print(f"\n📊 Total disponível: {sum(TOOLS_STATUS.values())}/{len(TOOLS_STATUS)}")
