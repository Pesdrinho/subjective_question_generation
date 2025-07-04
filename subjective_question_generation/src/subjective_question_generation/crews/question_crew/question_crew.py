"""
Question Crew - Geração de questões jurídicas com prompts dinâmicos.

Crew responsável por gerar o conteúdo inicial de questões jurídicas:
- Texto de apoio contextualizado  
- Perguntas estruturadas por tipo
- Tópicos de avaliação

VERSÃO MODULAR: Usa sistema de seleção condicional de prompts.
"""

from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
import os
import yaml
from pathlib import Path
from typing import Optional

from ...llms import gemini_flash_thinking, gpt4o_mini
from ...models.crew_outputs import QuestionCrewOutput
from ...models.base import TipoQuestao, TipoPeca
from ...tools import WebSearchTool
from ...question_config.prompt_selector import prompt_selector

# Constantes para modelos LLM
PROFESSOR_MODEL = gpt4o_mini
ESPECIALISTA_MODEL = gemini_flash_thinking

# Constantes para configuração
CONFIG_DIR = Path(__file__).parent / "config"
AGENTS_CONFIG = CONFIG_DIR / "agents.yaml"
TASKS_CONFIG = CONFIG_DIR / "tasks.yaml"

# Fontes jurídicas confiáveis para pesquisa
FONTES_JURIDICAS = [
    "stf.jus.br", "stj.jus.br", "tst.jus.br",
    "planalto.gov.br", "senado.leg.br"
]

@CrewBase
class QuestionCrew:
    """
    Crew para geração dos elementos iniciais de uma questão jurídica.
    
    VERSÃO MODULAR: Usa sistema de seleção condicional de prompts
    baseado no tipo de questão e peça.
    """

    def __init__(self):
        """Inicializa a QuestionCrew com configurações simplificadas."""
        super().__init__()
        
        # Carregar configurações básicas
        self.agents_config = self._load_yaml(AGENTS_CONFIG)
        self.tasks_config = self._load_yaml(TASKS_CONFIG)
        
        # Inicializar ferramenta de pesquisa
        self.web_search_tool = self._init_web_search_tool()
        
        # Armazenar inputs dinâmicos para geração de prompts
        self.disciplina = ""
        self.tipo_questao = TipoQuestao.PADRAO
        self.tipo_peca = None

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

    def configurar_inputs(self, disciplina: str, tipo_questao: TipoQuestao, tipo_peca: Optional[TipoPeca] = None):
        """
        Configura os inputs dinâmicos para geração de prompts.
        
        Args:
            disciplina: Disciplina jurídica
            tipo_questao: Tipo da questão
            tipo_peca: Tipo específico de peça (se aplicável)
        """
        self.disciplina = disciplina
        self.tipo_questao = tipo_questao
        self.tipo_peca = tipo_peca

    def obter_prompt_dinamico(self, task_name: str) -> str:
        """
        Obtém prompt dinâmico baseado no tipo de questão e peça.
        
        Args:
            task_name: Nome da task (gerar_texto_apoio ou gerar_perguntas_estruturadas)
            
        Returns:
            Prompt completo formatado
        """
        return prompt_selector.obter_prompt_usuario(
            disciplina=self.disciplina,
            tipo_questao=self.tipo_questao,
            tipo_peca=self.tipo_peca,
            task_name=task_name
        )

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
        """Task para geração do texto de apoio contextual com prompt dinâmico."""
        # Obter prompt dinâmico baseado no tipo de questão
        prompt_dinamico = self.obter_prompt_dinamico("gerar_texto_apoio")
        
        # Usar configuração base da task mas com prompt dinâmico
        task_config = self.tasks_config.get('gerar_texto_apoio', {}).copy()
        task_config['description'] = prompt_dinamico
        
        return Task(
            config=task_config,
            agent=self.professor_questoes()
        )

    @task
    def gerar_perguntas_estruturadas(self) -> Task:
        """Task para elaboração das perguntas estruturadas com prompt dinâmico."""
        # Obter prompt dinâmico baseado no tipo de questão
        prompt_dinamico = self.obter_prompt_dinamico("gerar_perguntas_estruturadas")
        
        # Usar configuração base da task mas com prompt dinâmico
        task_config = self.tasks_config.get('gerar_perguntas_estruturadas', {}).copy()
        task_config['description'] = prompt_dinamico
        
        return Task(
            config=task_config,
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

    # ===================================================================================================== #
    #                                    MÉTODO DE EXECUÇÃO                                                #
    # ===================================================================================================== #

    def executar_com_inputs(self, disciplina: str, tipo_questao: TipoQuestao, 
                           tipo_peca: Optional[TipoPeca] = None, **kwargs):
        """
        Executa a crew com inputs específicos, configurando prompts dinâmicos.
        
        Args:
            disciplina: Disciplina jurídica
            tipo_questao: Tipo da questão
            tipo_peca: Tipo específico de peça (se aplicável)
            **kwargs: Outros inputs para a crew
            
        Returns:
            Resultado da execução da crew
        """
        # Configurar inputs dinâmicos
        self.configurar_inputs(disciplina, tipo_questao, tipo_peca)
        
        # Preparar inputs para crew
        crew_inputs = {
            "disciplina": disciplina,
            "tipo_questao": tipo_questao.value,
            "tipo_peca": tipo_peca.value if tipo_peca else None,
            **kwargs
        }
        
        # Executar crew
        return self.crew().kickoff(inputs=crew_inputs)