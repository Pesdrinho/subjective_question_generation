"""
Modelos do sistema de geração de questões jurídicas.

ATUALIZAÇÃO IMPORTANTE:
Todos os modelos foram UNIFICADOS em schemas.py na raiz do projeto.
Este arquivo mantém apenas imports de compatibilidade.

Para novos desenvolvimentos, use:
from subjective_question_generation.schemas import FlowInput, QuestaoJuridica, etc.
"""

# IMPORTS DE COMPATIBILIDADE - Redirecionando para schemas unificados
from .schemas import (
    TipoQuestao,
    TipoPeca,
    TopicoAvaliacao,
    QuesitoCriterio,
    FlowInput,
    QuestaoJuridica,
    gerar_id_questao_deterministico
)

# Mantidos apenas para compatibilidade com código legado
from .schemas import (
    QuesitoPergunta
)

# Modelos de referências RAG
from .rag_references import (
    ReferenciaRAG,
    ReferenciasRAGCollection
)

# Exports para compatibilidade
__all__ = [
    # Base (redirecionados para schemas)
    'TipoQuestao',
    'TipoPeca', 
    'TopicoAvaliacao',
    'QuesitoCriterio',
    'QuesitosFixos',
    'QuesitoPergunta',
    
    # Flow models (redirecionados para schemas)
    'FlowInput',
    
    # Final output (redirecionados para schemas)
    'QuestaoJuridica',
    'gerar_id_questao_deterministico',
    
    # Referências RAG
    'ReferenciaRAG',
    'ReferenciasRAGCollection'
] 