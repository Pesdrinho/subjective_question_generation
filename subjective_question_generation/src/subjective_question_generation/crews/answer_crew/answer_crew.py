"""
Answer Crew - Geração de respostas padrão simplificada.

Crew responsável por criar padrões de resposta para questões jurídicas
seguindo documentação CrewAI.
"""

from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
import os
import yaml
from pathlib import Path
from typing import Optional

from ...utils.llms import gemini_flash, gpt4o_mini
from ...models.crew_outputs import AnswerCrewOutput
from ...models.base import TipoQuestao, TipoPeca
from ...tools import WebSearchTool

@CrewBase
class AnswerCrew():
    """Answer Crew simplificada conforme documentação CrewAI."""

    agents_config = 'config/agents.yaml'
    tasks_config = 'config/tasks.yaml'

    @agent
    def redator_respostas(self) -> Agent:
        """Agente especialista em elaboração de respostas."""
        config = self.agents_config['redator_respostas']
        
        return Agent(
            config=config,
            tools=[WebSearchTool()],
            llm=gpt4o_mini,
            verbose=False
        )

    @task
    def elaborar_respostas_estruturadas(self) -> Task:
        """Task para elaborar respostas estruturadas."""
        return Task(
            config=self.tasks_config['elaborar_respostas_estruturadas'],
            agent=self.redator_respostas(),
            output_pydantic=AnswerCrewOutput
        )

    @crew
    def crew(self) -> Crew:
        """Defines the crew structure."""
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            verbose=True,
            process=Process.sequential,
        ) 