"""Gates de publicação em modo observação."""

from .gates import (
    MODO_OBSERVACAO,
    GateResult,
    gate_citacao_sem_lastro,
    gate_escopo_documental,
    gate_lastro_do_bundle,
    gate_norma_revogada,
)

__all__ = [
    "MODO_OBSERVACAO",
    "GateResult",
    "gate_citacao_sem_lastro",
    "gate_escopo_documental",
    "gate_lastro_do_bundle",
    "gate_norma_revogada",
]
