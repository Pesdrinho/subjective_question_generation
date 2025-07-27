"""
Agentes LangGraph para substituir CrewAI Crews.

Este módulo substitui completamente as crews, mantendo
os mesmos outputs e interface através do QuestaoFlow.
"""

from .question_agent import QuestionAgent
from .answer_agent import AnswerAgent
from .agent_factory import LangGraphAgentFactory
from .state_models import LangGraphState

__all__ = [
    "QuestionAgent",
    "AnswerAgent", 
    "LangGraphAgentFactory",
    "LangGraphState"
] 