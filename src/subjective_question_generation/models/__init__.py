"""
Modelos do sistema de geração de questões jurídicas.

ATUALIZAÇÃO IMPORTANTE:
Todos os modelos foram UNIFICADOS em schemas.py na raiz do projeto.
Este arquivo mantém apenas imports de compatibilidade.

Para novos desenvolvimentos, use:
from subjective_question_generation.schemas import FlowInput, QuestaoJuridica, etc.
"""

# IMPORTS DE COMPATIBILIDADE - Redirecionando para schemas unificados
# Modelos de referências RAG
from .rag_references import ReferenciaRAG, ReferenciasRAGCollection

# Mantidos apenas para compatibilidade com código legado
from .schemas import (
    FlowInput,
    QuesitoCriterio,
    QuesitoPergunta,
    QuestaoJuridica,
    TipoPeca,
    TipoQuestao,
    TopicoAvaliacao,
    gerar_id_questao_deterministico,
)

# Exports para compatibilidade
__all__ = [
    # Flow models (redirecionados para schemas)
    'FlowInput',
    'QuesitoCriterio',
    'QuesitoPergunta',
    'QuesitosFixos',
    # Final output (redirecionados para schemas)
    'QuestaoJuridica',
    # Referências RAG
    'ReferenciaRAG',
    'ReferenciasRAGCollection',
    'TipoPeca',
    # Base (redirecionados para schemas)
    'TipoQuestao',
    'TopicoAvaliacao',
    'gerar_id_questao_deterministico'
] 