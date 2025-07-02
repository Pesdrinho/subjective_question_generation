from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.tasks.conditional_task import ConditionalTask
from crewai.tasks.task_output import TaskOutput
import os
import yaml
from ...llms import gemini_flash_thinking, gpt4_1_nano
from ...models.crew_outputs import AnswerCrewOutput
from ...tools import WebSearchTool, QdrantVectorTool

pesquisador_juridico_model = gpt4_1_nano
analista_doutrina_model = gemini_flash_thinking
redator_respostas_model = gemini_flash_thinking
especialista_parecer_model = gemini_flash_thinking
especialista_peca_model = gemini_flash_thinking
especialista_padrao_model = gemini_flash_thinking

@CrewBase
class AnswerCrew:
    agents_config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config/agents.yaml')
    tasks_config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config/tasks.yaml')
    
    def __init__(self):
        super().__init__()
        self.agents_config = self._load_yaml_config(self.agents_config_path)
        self.tasks_config = self._load_yaml_config(self.tasks_config_path)
        self.web_search_tool = None
        self.vector_search_tool = None
        try:
            self.web_search_tool = WebSearchTool(
                max_results=10,
                include_sources=[
                    "stf.jus.br", "stj.jus.br", "tst.jus.br",
                    "planalto.gov.br", "senado.leg.br", "conjur.com.br"
                ]
            )
        except Exception:
            pass
        try:
            self.vector_search_tool = QdrantVectorTool(
                collection_name="juridical_documents",
                max_results=8,
                min_similarity=0.7
            )
        except Exception:
            pass

    def _load_yaml_config(self, config_path):
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as file:
                    return yaml.safe_load(file)
            return {}
        except Exception:
            return {}

    def _is_parecer(self, output: TaskOutput) -> bool:
        if hasattr(self, 'crew_inputs') and 'tipo_questao' in self.crew_inputs:
            return self.crew_inputs['tipo_questao'].lower() == 'parecer'
        if hasattr(output, 'raw') and isinstance(output.raw, dict):
            if 'tipo_questao' in output.raw:
                return output.raw['tipo_questao'].lower() == 'parecer'
            question_data = output.raw.get('question_data', {})
            return question_data.get('tipo_questao', '').lower() == 'parecer'
        return False

    def _is_peca(self, output: TaskOutput) -> bool:
        if hasattr(self, 'crew_inputs') and 'tipo_questao' in self.crew_inputs:
            return self.crew_inputs['tipo_questao'].lower() == 'peca'
        if hasattr(output, 'raw') and isinstance(output.raw, dict):
            if 'tipo_questao' in output.raw:
                return output.raw['tipo_questao'].lower() == 'peca'
            question_data = output.raw.get('question_data', {})
            return question_data.get('tipo_questao', '').lower() == 'peca'
        return False

    def _is_padrao(self, output: TaskOutput) -> bool:
        if hasattr(self, 'crew_inputs') and 'tipo_questao' in self.crew_inputs:
            tipo = self.crew_inputs['tipo_questao'].lower()
            return tipo == 'padrao' or tipo == ''
        if hasattr(output, 'raw') and isinstance(output.raw, dict):
            if 'tipo_questao' in output.raw:
                tipo = output.raw['tipo_questao'].lower()
                return tipo == 'padrao' or tipo == ''
            question_data = output.raw.get('question_data', {})
            tipo = question_data.get('tipo_questao', '').lower()
            return tipo == 'padrao' or tipo == ''
        return True

    @agent
    def pesquisador_juridico(self) -> Agent:
        tools = []
        if self.web_search_tool:
            tools.append(self.web_search_tool)
        if self.vector_search_tool:
            tools.append(self.vector_search_tool)
        config_source = self.agents_config.get('pesquisador_juridico', {
            'role': 'Pesquisador Jurídico Especializado',
            'goal': 'Pesquisar fundamentos jurídicos atualizados para sustentar padrões de resposta precisos e contemporâneos.',
            'backstory': 'Você é um pesquisador jurídico altamente especializado com experiência em bases de dados jurídicas.'
        })
        return Agent(
            config=config_source,
            llm=pesquisador_juridico_model,
            tools=tools,
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def analista_doutrina(self) -> Agent:
        tools = []
        if self.web_search_tool:
            tools.append(self.web_search_tool)
        config_source = self.agents_config.get('analista_doutrina', {
            'role': 'Analista de Doutrina e Jurisprudência',
            'goal': 'Analisar e sintetizar informações jurídicas para fundamentar tecnicamente os padrões de resposta.',
            'backstory': 'Você é um analista jurídico experiente com profundo conhecimento e capacidade de síntese.'
        })
        return Agent(
            config=config_source,
            llm=analista_doutrina_model,
            tools=tools,
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def redator_respostas(self) -> Agent:
        config_source = self.agents_config.get('redator_respostas', {
            'role': 'Redator de Padrões de Resposta Jurídica',
            'goal': 'Elaborar padrões de resposta estruturados, didáticos e tecnicamente precisos.',
            'backstory': 'Você é um especialista em redação jurídica com vasta experiência na elaboração de padrões de resposta.'
        })
        return Agent(
            config=config_source,
            llm=redator_respostas_model,
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def especialista_parecer(self) -> Agent:
        return Agent(
            role="Especialista em Pareceres Jurídicos",
            goal="Gerar padrões de resposta e sugestões formais para questões tipo PARECER.",
            backstory="""Você é um especialista em elaboração de pareceres jurídicos com vasta experiência 
            em órgãos públicos. Domina a estrutura formal de pareceres (Relatório + Fundamentação + Conclusão) 
            e sabe criar tanto padrões explicativos para estudo quanto sugestões de texto final que o candidato 
            escreveria como resposta formal ao órgão consultante.""",
            llm=especialista_parecer_model,
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def especialista_peca(self) -> Agent:
        return Agent(
            role="Especialista em Peças Processuais",
            goal="Gerar padrões de resposta e estratégias de defesa para questões tipo PEÇA.",
            backstory="""Você é um especialista em advocacy e defesa processual com ampla experiência 
            em diferentes tipos de peças (contestação, apelação, recursos). Domina estratégias de defesa 
            e sabe criar tanto padrões explicativos quanto sugestões de texto que o candidato escreveria 
            como procurador defendendo efetivamente o caso.""",
            llm=especialista_peca_model,
            verbose=True,
            allow_delegation=False,
        )

    @agent
    def especialista_padrao(self) -> Agent:
        return Agent(
            role="Especialista em Questões Didáticas",
            goal="Gerar padrões de resposta didáticos e sugestões educativas para questões tipo PADRÃO.",
            backstory="""Você é um especialista em educação jurídica com profundo conhecimento pedagógico. 
            Domina a criação de padrões de resposta didáticos que maximizam o aprendizado e sabe elaborar 
            sugestões de resposta que demonstram como o candidato deveria aplicar o conhecimento de forma 
            clara e estruturada.""",
            llm=especialista_padrao_model,
            verbose=True,
            allow_delegation=False,
        )

    # ===================================================================================================== #
    #                                         DEFINIÇÃO DAS TAREFAS                                        #
    # ===================================================================================================== #
    
    @task
    def pesquisar_fundamentos(self) -> Task:
        config_source = self.tasks_config.get('pesquisar_fundamentos', {
            'description': 'Pesquisar fundamentos jurídicos atualizados com base nas questões fornecidas.',
            'expected_output': 'Relatório detalhado com fundamentos jurídicos encontrados.'
        })
        return Task(
            config=config_source,
            agent=self.pesquisador_juridico()
        )

    @task
    def analisar_jurisprudencia(self) -> Task:
        config_source = self.tasks_config.get('analisar_jurisprudencia', {
            'description': 'Analisar a jurisprudência e doutrina relacionada às questões.',
            'expected_output': 'Análise estruturada da jurisprudência pertinente.'
        })
        return Task(
            config=config_source,
            agent=self.analista_doutrina(),
            context=[self.pesquisar_fundamentos()]
        )

    def gerar_resposta_parecer(self) -> ConditionalTask:
        return ConditionalTask(
            description="""
            Gere padrões de resposta específicos para questões tipo PARECER.
            
            **ESTRUTURA ESPECÍFICA PARA PARECER:**
            
            1. **PADRÃO DE RESPOSTA** (explicativo e didático):
               - Análise detalhada dos questionamentos apresentados no parecer
               - Fundamentação jurídica completa com doutrina e jurisprudência
               - Explicação dos institutos jurídicos envolvidos
               - Orientações sobre como estruturar a resposta
            
            2. **SUGESTÃO DE RESPOSTA** (texto final formal):
               - Texto que o candidato escreveria como resposta ao órgão consultante
               - Linguagem formal e técnica apropriada
               - Estrutura: Relatório → Fundamentação → Conclusão
               - Tom profissional de consultor jurídico
            
            **FOCO**: Capacidade de análise jurídica, fundamentação sólida e redação formal.
            """,
            expected_output="""
            JSON seguindo o modelo AnswerCrewOutput com foco em PARECER:
            - padrao_resposta: padrão unificado que integra análise explicativa e orientações formais
            - question_crew_id: referência ao output da Question Crew
            """,
            condition=self._is_parecer,
            agent=self.especialista_parecer(),
            context=[self.pesquisar_fundamentos()],
            output_pydantic=AnswerCrewOutput
        )

    def gerar_resposta_peca(self) -> ConditionalTask:
        return ConditionalTask(
            description="""
            Gere padrões de resposta específicos para questões tipo PEÇA PROCESSUAL.
            
            **ESTRUTURA ESPECÍFICA PARA PEÇA:**
            
            1. **PADRÃO DE RESPOSTA** (explicativo e didático):
               - Análise da situação fática e contexto processual
               - Estratégias de defesa e argumentação jurídica
               - Fundamentos processuais e materiais aplicáveis
               - Orientações sobre técnica de peticionamento
            
            2. **SUGESTÃO DE RESPOSTA** (texto final processual):
               - Texto que o candidato escreveria como procurador no processo
               - Linguagem processual adequada ao tipo de peça
               - Estrutura conforme o tipo específico (contestação, recurso, etc.)
               - Tom profissional de defesa jurídica
            
            **FOCO**: Estratégia processual, argumentação jurídica e técnica de defesa.
            """,
            expected_output="""
            JSON seguindo o modelo AnswerCrewOutput com foco em PEÇA:
            - padrao_resposta: padrão unificado que integra estratégia processual e técnica de defesa
            - question_crew_id: referência ao output da Question Crew
            """,
            condition=self._is_peca,
            agent=self.especialista_peca(),
            context=[self.pesquisar_fundamentos()],
            output_pydantic=AnswerCrewOutput
        )

    def gerar_resposta_padrao(self) -> ConditionalTask:
        return ConditionalTask(
            description="""
            Gere padrões de resposta específicos para questões tipo PADRÃO.
            1. PADRÃO DE RESPOSTA: explanação dos conceitos, fundamentação, exemplos práticos, material de estudo.
            2. SUGESTÃO DE RESPOSTA: texto educativo, linguagem clara e técnica.
            """,
            expected_output="""
            JSON seguindo o modelo AnswerCrewOutput com foco em QUESTÃO PADRÃO:
            - padrao_resposta: padrão unificado que integra conhecimento técnico e aplicação didática
            - question_crew_id: referência ao output da Question Crew
            """,
            condition=self._is_padrao,
            agent=self.especialista_padrao(),
            context=[self.pesquisar_fundamentos()],
            output_pydantic=AnswerCrewOutput
        )

    @crew
    def crew(self) -> Crew:
        agents_list = [
            self.pesquisador_juridico(),
            self.especialista_parecer(),
            self.especialista_peca(),
            self.especialista_padrao()
        ]
        tasks_list = [
            self.pesquisar_fundamentos(),
            self.gerar_resposta_parecer(),
            self.gerar_resposta_peca(),
            self.gerar_resposta_padrao()
        ]
        return Crew(
            agents=agents_list,
            tasks=tasks_list,
            verbose=True,
            process=Process.sequential,
        ) 