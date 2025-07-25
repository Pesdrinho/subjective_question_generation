"""
Question Crew - Geração de questões jurídicas simplificada.

Crew responsável por gerar o conteúdo inicial de questões jurídicas
seguindo documentação CrewAI.
"""

from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
import os
import yaml
from pathlib import Path
from typing import Optional

from ...utils.llms import gemini_flash, gpt4o_mini
from ...models.crew_outputs import QuestionCrewOutput
from ...models.base import TipoQuestao, TipoPeca
from ...tools import WebSearchTool

@CrewBase
class QuestionCrew():
    """Question Crew simplificada conforme documentação CrewAI."""

    agents_config = 'config/agents.yaml'
    tasks_config = 'config/tasks.yaml'

    @agent
    def professor_questoes(self) -> Agent:
        """Agente professor para geração de questões."""
        config = self.agents_config['professor_questoes']
        
        return Agent(
            config=config,
            tools=[WebSearchTool()],
            llm=gemini_flash,
            verbose=False
        )

    @task
    def gerar_texto_apoio(self) -> Task:
        """Task para gerar texto de apoio."""
        return Task(
            config=self.tasks_config['gerar_texto_apoio'],
            agent=self.professor_questoes(),
            output_pydantic=QuestionCrewOutput
        )

    @crew
    def crew(self) -> Crew:
        """Defines the crew structure."""
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            verbose=True,
            process=Process.sequential
        )