"""
Sistema de Geração de Questões Jurídicas para Concursos Públicos.

Este pacote fornece um sistema completo para geração, formatação e 
armazenamento de questões jurídicas para provas orais de concursos públicos.

"""

# Modelos unificados
from .models.schemas import FlowInput, QuestaoJuridica, TipoQuestao, TipoPeca

# Função principal legada (compatibilidade) - IMPORT DESATIVADO (Py3.14 Incompatível)
# from .main import executar_fluxo_principal

# FUNÇÃO ÚNICA PARA EXECUÇÃO (USAR SEMPRE ESTA) - IMPORT DESATIVADO (Py3.14 Incompatível)
# from .flow_executor import run_flow, run_flow_async

# Versão do pacote
__version__ = '2.0.0'

# Exportações limpas
__all__ = [
    # Modelos principais (schemas unificados)
    'FlowInput',
    'QuestaoJuridica',
    'TipoQuestao',
    'TipoPeca',
    
    # Função principal legada (compatibilidade)
    'executar_fluxo_principal',
    
    # FUNÇÃO ÚNICA PARA EXECUÇÃO (PRINCIPAL)
    'run_flow',
    'run_flow_async'
]



