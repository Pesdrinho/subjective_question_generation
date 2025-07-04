"""
Módulo de crews para o sistema de geração de questões jurídicas.

SISTEMA SIMPLIFICADO - apenas 2 crews essenciais:
- QuestionCrew: Geração da questão base
- AnswerCrew: Geração de padrões de resposta
- FormatterCrew: REMOVIDA - substituída por formatação determinística
"""

from .question_crew.question_crew import QuestionCrew
from .answer_crew.answer_crew import AnswerCrew
# FormatterCrew REMOVIDA - formatação agora é determinística

__all__ = [
    "QuestionCrew",
    "AnswerCrew"
    # "FormatterCrew" REMOVIDA
] 