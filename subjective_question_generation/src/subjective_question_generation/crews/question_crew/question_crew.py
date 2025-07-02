"""
Question Crew - Geração de questões jurídicas base.

Crew responsável por gerar o conteúdo inicial de questões jurídicas:
- Texto de apoio contextualizado  
- Perguntas estruturadas por tipo
- Tópicos de avaliação
"""

from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
import os
import yaml
from pathlib import Path
from typing import Optional

from ...llms import gemini_flash_thinking, gpt4o_mini
from ...models.crew_outputs import QuestionCrewOutput
from ...tools import WebSearchTool

# Constantes para modelos LLM
PROFESSOR_MODEL = gpt4o_mini
ESPECIALISTA_MODEL = gemini_flash_thinking

# Constantes para configuração
CONFIG_DIR = Path(__file__).parent / "config"
AGENTS_CONFIG = CONFIG_DIR / "agents.yaml"
TASKS_CONFIG = CONFIG_DIR / "tasks.yaml" 
PROMPTS_CONFIG = CONFIG_DIR / "prompts.yaml"

# Fontes jurídicas confiáveis para pesquisa
FONTES_JURIDICAS = [
    "stf.jus.br", "stj.jus.br", "tst.jus.br",
    "planalto.gov.br", "senado.leg.br"
]

@CrewBase
class QuestionCrew:
    """
    Crew para geração dos elementos iniciais de uma questão jurídica.
    
    Responsabilidades:
    1. Gerar texto de apoio contextualizado por tipo de questão
    2. Elaborar perguntas estruturadas conforme especificações
    3. Criar tópicos de avaliação apropriados à disciplina
    """

    def __init__(self):
        """Inicializa a QuestionCrew com configurações simplificadas."""
        super().__init__()
        
        # Carregar configurações (sem validações desnecessárias)
        self.agents_config = self._load_yaml(AGENTS_CONFIG)
        self.tasks_config = self._load_yaml(TASKS_CONFIG)
        self.prompts_config = self._load_yaml(PROMPTS_CONFIG)
        
        # Inicializar ferramenta de pesquisa (simplificado)
        self.web_search_tool = self._init_web_search_tool()

    def _load_yaml(self, file_path: Path) -> dict:
        """Carrega arquivo YAML de forma simplificada."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file) or {}
        except (FileNotFoundError, yaml.YAMLError):
            return {}

    def _init_web_search_tool(self) -> Optional[WebSearchTool]:
        """Inicializa ferramenta de busca web de forma simplificada."""
        try:
            return WebSearchTool(
                max_results=8,
                include_sources=FONTES_JURIDICAS
            )
        except Exception:
            return None

    def _build_prompt(self, task_name: str, **kwargs) -> str:
        """
        Constrói prompt detalhado usando o arquivo prompts.yaml.
        
        Args:
            task_name: Nome da task (gerar_texto_apoio, gerar_perguntas_estruturadas)
            **kwargs: Variáveis para interpolação no prompt
            
        Returns:
            Prompt completo formatado
        """
        if not self.prompts_config.get(task_name):
            return ""
            
        prompt_config = self.prompts_config[task_name]
        
        # Montar prompt completo
        sections = [
            prompt_config.get('prompt_base', ''),
            prompt_config.get('instrucoes_parecer', ''),
            prompt_config.get('instrucoes_peca', ''),
            prompt_config.get('instrucoes_padrao', ''),
            prompt_config.get('caracteristicas_gerais', ''),
            prompt_config.get('estrutura_output', ''),
            prompt_config.get('topicos_avaliacao', ''),
            prompt_config.get('output_esperado', ''),
            prompt_config.get('output_final', '')
        ]
        
        # Filtrar seções vazias e juntar
        prompt = '\n\n'.join(filter(None, sections))
        
        # Formatar com variáveis fornecidas
        try:
            return prompt.format(**kwargs)
        except KeyError:
            return prompt

    # ===================================================================================================== #
    #                                         AGENTES                                                      #
    # ===================================================================================================== #

    @agent
    def professor_questoes(self) -> Agent:
        """Agente especialista em elaboração de questões jurídicas."""
        tools = [self.web_search_tool] if self.web_search_tool else []
        
        return Agent(
            config=self.agents_config.get('professor_questoes', {}),
            llm=PROFESSOR_MODEL,
            tools=tools,
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def especialista_materia(self) -> Agent:
        """Agente especialista na matéria jurídica específica."""
        return Agent(
            config=self.agents_config.get('especialista_materia', {}),
            llm=ESPECIALISTA_MODEL,
            verbose=True,
            allow_delegation=False,
        )

    # ===================================================================================================== #
    #                                         TASKS                                                        #
    # ===================================================================================================== #

    @task
    def gerar_texto_apoio(self) -> Task:
        """Task para geração do texto de apoio contextual."""
        return Task(
            config=self.tasks_config.get('gerar_texto_apoio', {}),
            agent=self.professor_questoes()
        )

    @task
    def gerar_perguntas_estruturadas(self) -> Task:
        """Task para elaboração das perguntas estruturadas."""
        return Task(
            config=self.tasks_config.get('gerar_perguntas_estruturadas', {}),
            agent=self.especialista_materia(),
            context=[self.gerar_texto_apoio()],
            output_pydantic=QuestionCrewOutput
        )

    # ===================================================================================================== #
    #                                         CREW                                                         #
    # ===================================================================================================== #

    @crew
    def crew(self) -> Crew:
        """Cria e retorna a crew configurada."""
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            verbose=True,
            process=Process.sequential,
        )