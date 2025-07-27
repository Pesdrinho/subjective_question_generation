"""
Factory para criar e configurar agentes LangGraph.
Centraliza a criação de workflows LangGraph.
"""

from typing import Dict, Any
from langgraph.graph import StateGraph, END, START
import time

from .question_agent import QuestionAgent
from .answer_agent import AnswerAgent
from .state_models import LangGraphState

class LangGraphAgentFactory:
    """
    Factory para criar e configurar agentes LangGraph.
    
    Esta classe substitui a orquestração que era feita pelas crews,
    mas mantém a mesma interface através do QuestaoFlow.
    """
    
    @staticmethod
    def create_question_generation_workflow() -> StateGraph:
        """
        Cria o workflow completo para geração de questões.
        
        Este workflow substitui a chamada sequencial de:
        QuestionCrew → AnswerCrew
        
        Returns:
            StateGraph compilado pronto para execução
        """
        
        # Criar agentes
        question_agent = QuestionAgent()
        answer_agent = AnswerAgent()
        
        # Criar StateGraph
        workflow = StateGraph(LangGraphState)
        
        # Adicionar nodes (substituindo crews)
        workflow.add_node("question_agent", question_agent.create_agent_node())
        workflow.add_node("answer_agent", answer_agent.create_agent_node())
        
        # Definir fluxo (IGUAL ao atual: question → answer → end)
        workflow.add_edge(START, "question_agent")
        workflow.add_edge("question_agent", "answer_agent")
        workflow.add_edge("answer_agent", END)
        
        # Compilar workflow
        return workflow.compile()
    
    @staticmethod
    def create_initial_state(
        disciplina: str,
        tipo_questao: str,
        tipo_peca: str = None,
        numero_perguntas: int = 2,
        environment: str = "prod",
        prompts_selecionados: Dict[str, str] = None,
        execution_id: str = None
    ) -> LangGraphState:
        """
        Cria estado inicial para o workflow LangGraph.
        
        Args:
            disciplina: Nome da disciplina jurídica
            tipo_questao: Tipo da questão (padrao, parecer, peca)
            tipo_peca: Tipo específico de peça (se aplicável)
            numero_perguntas: Número de perguntas a gerar
            environment: Ambiente de execução
            prompts_selecionados: Prompts dinâmicos selecionados
            execution_id: ID da execução
            
        Returns:
            LangGraphState inicializado
        """
        from ..models.base import TipoQuestao, TipoPeca
        
        return LangGraphState(
            disciplina=disciplina,
            tipo_questao=TipoQuestao(tipo_questao),
            tipo_peca=TipoPeca(tipo_peca) if tipo_peca else None,
            numero_perguntas=numero_perguntas,
            environment=environment,
            messages=[],
            question_output=None,
            answer_output=None,
            prompts_selecionados=prompts_selecionados or {},
            current_step="initialized",
            quesitos_variaveis=[],
            execution_id=execution_id or f"exec_{int(time.time())}",
            step_count=0,
            tempo_inicio=time.time()
        ) 