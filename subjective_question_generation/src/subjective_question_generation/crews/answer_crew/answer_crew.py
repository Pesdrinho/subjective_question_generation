from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
import os
import yaml
from pathlib import Path
from typing import Optional

from ...llms import gemini_flash_thinking, gemini_flash, gpt4_1_nano
from ...models.crew_outputs import AnswerCrewOutput
from ...models.base import TipoQuestao, TipoPeca
from ...tools import WebSearchTool, QdrantVectorTool
from ...question_config.prompt_selector import prompt_selector

# Constantes para modelos LLM
PESQUISADOR_MODEL = gemini_flash
ANALISTA_MODEL = gemini_flash_thinking
ESPECIALISTA_MODEL = gemini_flash_thinking

# Constantes para configuração
CONFIG_DIR = Path(__file__).parent / "config"
AGENTS_CONFIG = CONFIG_DIR / "agents.yaml"
TASKS_CONFIG = CONFIG_DIR / "tasks.yaml"

# Fontes jurídicas confiáveis para pesquisa
FONTES_JURIDICAS = [
    "stf.jus.br", "stj.jus.br", "tst.jus.br",
    "planalto.gov.br", "senado.leg.br", "conjur.com.br"
]

@CrewBase
class AnswerCrew:
    """
    Crew para geração de padrões de resposta jurídica.
    
    VERSÃO MODULAR: Usa sistema de seleção condicional de prompts
    baseado no tipo de questão e peça, eliminando ConditionalTasks.
    """

    def __init__(self):
        """Inicializa a AnswerCrew com configurações simplificadas."""
        super().__init__()
        
        # Carregar configurações básicas
        self.agents_config = self._load_yaml(AGENTS_CONFIG)
        self.tasks_config = self._load_yaml(TASKS_CONFIG)
        
        # Inicializar ferramentas de busca
        self.web_search_tool = self._init_web_search_tool()
        self.vector_search_tool = self._init_vector_search_tool()
        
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
                max_results=10,
                include_sources=FONTES_JURIDICAS
            )
        except Exception:
            return None

    def _init_vector_search_tool(self) -> Optional[QdrantVectorTool]:
        """Inicializa ferramenta de busca vetorial de forma simplificada."""
        try:
            return QdrantVectorTool(
                collection_name="juridical_documents",
                max_results=8,
                min_similarity=0.7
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
            task_name: Nome da task (gerar_padrao_resposta)
            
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
    def pesquisador_juridico(self) -> Agent:
        """Agente especialista em pesquisa de fundamentos jurídicos."""
        tools = []
        if self.web_search_tool:
            tools.append(self.web_search_tool)
        if self.vector_search_tool:
            tools.append(self.vector_search_tool)
        
        return Agent(
            config=self.agents_config.get('pesquisador_juridico', {}),
            llm=PESQUISADOR_MODEL,
            tools=tools,
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def analista_doutrina(self) -> Agent:
        """Agente especialista em análise de doutrina e jurisprudência."""
        tools = []
        if self.web_search_tool:
            tools.append(self.web_search_tool)
        
        return Agent(
            config=self.agents_config.get('analista_doutrina', {}),
            llm=ANALISTA_MODEL,
            tools=tools,
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def especialista_resposta(self) -> Agent:
        """Agente único especialista em elaboração de padrões de resposta com prompts dinâmicos."""
        return Agent(
            config=self.agents_config.get('redator_respostas', {}),
            llm=ESPECIALISTA_MODEL,
            verbose=True,
            allow_delegation=False,
        )

    # ===================================================================================================== #
    #                                         TASKS                                                        #
    # ===================================================================================================== #

    @task
    def pesquisar_fundamentos(self) -> Task:
        """Task para pesquisa de fundamentos jurídicos (mantida como está)."""
        return Task(
            config=self.tasks_config.get('pesquisar_fundamentos', {}),
            agent=self.pesquisador_juridico()
        )

    @task
    def analisar_jurisprudencia(self) -> Task:
        """Task para análise de doutrina e jurisprudência (mantida como está)."""
        return Task(
            config=self.tasks_config.get('analisar_jurisprudencia', {}),
            agent=self.analista_doutrina(),
            context=[self.pesquisar_fundamentos()]
        )

    @task
    def gerar_padrao_resposta(self) -> Task:
        """Task para elaboração do padrão de resposta com prompt dinâmico."""
        # Obter prompt dinâmico baseado no tipo de questão
        prompt_dinamico = self.obter_prompt_dinamico("gerar_padrao_resposta")
        
        # Usar configuração base da task mas com prompt dinâmico
        task_config = self.tasks_config.get('elaborar_respostas_estruturadas', {}).copy()
        task_config['description'] = prompt_dinamico
        
        return Task(
            config=task_config,
            agent=self.especialista_resposta(),
            context=[self.pesquisar_fundamentos(), self.analisar_jurisprudencia()],
            output_pydantic=AnswerCrewOutput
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
            **kwargs: Outros inputs para a crew (question_crew_output, etc.)
            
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