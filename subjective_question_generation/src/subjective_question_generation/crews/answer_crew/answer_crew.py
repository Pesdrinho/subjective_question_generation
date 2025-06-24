from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.tasks.conditional_task import ConditionalTask
from crewai.tasks.task_output import TaskOutput
import os
import json
import yaml
from ...llms import gemini_flash_thinking, gemini_flash, gemini_flash, gpt4_1_nano
from ...models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput
from ...models.base import PerguntaComResposta
from ...tools import WebSearchTool, QdrantVectorTool
from typing import Dict, Any, List, Optional

@CrewBase
class AnswerCrew:
    """
    Crew responsável pela geração de padrões de resposta para questões jurídicas.
    
    Utiliza Conditional Tasks para processar diferentes tipos de questão de forma modular:
    - PARECER: Padrão explicativo + Sugestão de resposta formal
    - PECA: Padrão explicativo + Estratégia de defesa processual  
    - PADRAO: Padrão explicativo + Sugestão de resposta didática
    """
    
    # Configurações dos agentes e tarefas via YAML
    agents_config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config/agents.yaml')
    tasks_config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config/tasks.yaml')
    
    def __init__(self):
        """Inicializa a AnswerCrew com ferramentas configuradas."""
        super().__init__()
        
        # Carregar configurações YAML
        self.agents_config = self._load_yaml_config(self.agents_config_path)
        self.tasks_config = self._load_yaml_config(self.tasks_config_path)
        
        # Inicializar ferramentas modulares
        try:
            self.web_search_tool = WebSearchTool(
                max_results=10,
                include_sources=[
                    "stf.jus.br", "stj.jus.br", "tst.jus.br",
                    "planalto.gov.br", "senado.leg.br", "conjur.com.br"
                ]
            )
        except Exception as e:
            print(f"Aviso: Ferramenta de busca web não disponível: {e}")
            self.web_search_tool = None
        
        try:
            self.vector_search_tool = QdrantVectorTool(
                collection_name="juridical_documents",
                max_results=8,
                min_similarity=0.7
            )
        except Exception as e:
            print(f"Aviso: Ferramenta de busca vetorial não disponível: {e}")
            self.vector_search_tool = None

    def _load_yaml_config(self, config_path: str) -> Dict[str, Any]:
        """
        Carrega configuração YAML de forma segura.
        
        Args:
            config_path: Caminho para o arquivo YAML
            
        Returns:
            Dicionário com a configuração ou configuração padrão
        """
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as file:
                    return yaml.safe_load(file)
            else:
                print(f"Aviso: Arquivo de configuração não encontrado: {config_path}")
                return {}
        except Exception as e:
            print(f"Erro ao carregar configuração YAML de {config_path}: {e}")
            return {}

    # ===================================================================================================== #
    #                                    FUNÇÕES DE CONDIÇÃO                                              #
    # ===================================================================================================== #
    
    def _is_parecer(self, output: TaskOutput) -> bool:
        """Verifica se o tipo de questão é PARECER."""
        try:
            # Primeira tentativa: verificar através dos inputs do crew
            if hasattr(self, 'crew_inputs') and 'tipo_questao' in self.crew_inputs:
                return self.crew_inputs['tipo_questao'].lower() == 'parecer'
            
            # Segunda tentativa: verificar através do contexto da task anterior
            if hasattr(output, 'raw') and isinstance(output.raw, dict):
                # Pode estar diretamente nos dados
                if 'tipo_questao' in output.raw:
                    return output.raw['tipo_questao'].lower() == 'parecer'
                # Ou dentro de question_data
                question_data = output.raw.get('question_data', {})
                return question_data.get('tipo_questao', '').lower() == 'parecer'
            
            return False
        except Exception:
            return False
    
    def _is_peca(self, output: TaskOutput) -> bool:
        """Verifica se o tipo de questão é PEÇA."""
        try:
            # Primeira tentativa: verificar através dos inputs do crew
            if hasattr(self, 'crew_inputs') and 'tipo_questao' in self.crew_inputs:
                return self.crew_inputs['tipo_questao'].lower() == 'peca'
            
            # Segunda tentativa: verificar através do contexto da task anterior
            if hasattr(output, 'raw') and isinstance(output.raw, dict):
                # Pode estar diretamente nos dados
                if 'tipo_questao' in output.raw:
                    return output.raw['tipo_questao'].lower() == 'peca'
                # Ou dentro de question_data
                question_data = output.raw.get('question_data', {})
                return question_data.get('tipo_questao', '').lower() == 'peca'
            
            return False
        except Exception:
            return False
    
    def _is_padrao(self, output: TaskOutput) -> bool:
        """Verifica se o tipo de questão é PADRÃO."""
        try:
            # Primeira tentativa: verificar através dos inputs do crew
            if hasattr(self, 'crew_inputs') and 'tipo_questao' in self.crew_inputs:
                tipo = self.crew_inputs['tipo_questao'].lower()
                return tipo == 'padrao' or tipo == ''
            
            # Segunda tentativa: verificar através do contexto da task anterior
            if hasattr(output, 'raw') and isinstance(output.raw, dict):
                # Pode estar diretamente nos dados
                if 'tipo_questao' in output.raw:
                    tipo = output.raw['tipo_questao'].lower()
                    return tipo == 'padrao' or tipo == ''
                # Ou dentro de question_data
                question_data = output.raw.get('question_data', {})
                tipo = question_data.get('tipo_questao', '').lower()
                return tipo == 'padrao' or tipo == ''
            
            return True  # Default para PADRAO
        except Exception:
            return True  # Default para PADRAO

    # ===================================================================================================== #
    #                                         DEFINIÇÃO DOS AGENTES                                        #
    # ===================================================================================================== #
    
    @agent
    def pesquisador_juridico(self) -> Agent:
        """
        Agente responsável por pesquisar informações jurídicas atualizadas.
        Especialista em busca de doutrina, jurisprudência e legislação.
        """
        tools = []
        if self.web_search_tool:
            tools.append(self.web_search_tool)
        if self.vector_search_tool:
            tools.append(self.vector_search_tool)
        
        # Configuração do agente
        if self.agents_config and 'pesquisador_juridico' in self.agents_config:
            config_source = self.agents_config['pesquisador_juridico']
        else:
            # Configuração manual de fallback
            config_source = {
                'role': 'Pesquisador Jurídico Especializado',
                'goal': 'Pesquisar fundamentos jurídicos atualizados para sustentar padrões de resposta precisos e contemporâneos.',
                'backstory': 'Você é um pesquisador jurídico altamente especializado com experiência em bases de dados jurídicas.'
            }
        
        return Agent(
            config=config_source,
            llm=gpt4_1_nano,
            tools=tools,
            verbose=True,
            allow_delegation=False,
        )
    
    @agent
    def analista_doutrina(self) -> Agent:
        """
        Agente especialista em análise doutrinária e jurisprudencial.
        Responsável por analisar e sintetizar informações jurídicas.
        """
        tools = []
        if self.web_search_tool:
            tools.append(self.web_search_tool)
        
        # Configuração do agente
        if self.agents_config and 'analista_doutrina' in self.agents_config:
            config_source = self.agents_config['analista_doutrina']
        else:
            # Configuração manual de fallback
            config_source = {
                'role': 'Analista de Doutrina e Jurisprudência',
                'goal': 'Analisar e sintetizar informações jurídicas para fundamentar tecnicamente os padrões de resposta.',
                'backstory': 'Você é um analista jurídico experiente com profundo conhecimento e capacidade de síntese.'
            }
        
        return Agent(
            config=config_source,
            llm=gemini_flash_thinking,
            tools=tools,
            verbose=True,
            allow_delegation=False,
        )
    
    @agent
    def redator_respostas(self) -> Agent:
        """
        Agente responsável por elaborar padrões de resposta estruturados.
        Especialista em redação técnica e didática jurídica.
        """
        # Configuração do agente
        if self.agents_config and 'redator_respostas' in self.agents_config:
            config_source = self.agents_config['redator_respostas']
        else:
            # Configuração manual de fallback
            config_source = {
                'role': 'Redator de Padrões de Resposta Jurídica',
                'goal': 'Elaborar padrões de resposta estruturados, didáticos e tecnicamente precisos.',
                'backstory': 'Você é um especialista em redação jurídica com vasta experiência na elaboração de padrões de resposta.'
            }
        
        return Agent(
            config=config_source,
            llm=gemini_flash,
            verbose=True,
            allow_delegation=False,
        )
    
    @agent
    def especialista_parecer(self) -> Agent:
        """Agente especializado em geração de padrões de resposta para PARECERES."""
        return Agent(
            role="Especialista em Pareceres Jurídicos",
            goal="Gerar padrões de resposta e sugestões formais para questões tipo PARECER.",
            backstory="""Você é um especialista em elaboração de pareceres jurídicos com vasta experiência 
            em órgãos públicos. Domina a estrutura formal de pareceres (Relatório + Fundamentação + Conclusão) 
            e sabe criar tanto padrões explicativos para estudo quanto sugestões de texto final que o candidato 
            escreveria como resposta formal ao órgão consultante.""",
            llm=gemini_flash_thinking,
            verbose=True,
            allow_delegation=False,
        )
    
    @agent
    def especialista_peca(self) -> Agent:
        """Agente especializado em geração de padrões de resposta para PEÇAS PROCESSUAIS."""
        return Agent(
            role="Especialista em Peças Processuais",
            goal="Gerar padrões de resposta e estratégias de defesa para questões tipo PEÇA.",
            backstory="""Você é um especialista em advocacy e defesa processual com ampla experiência 
            em diferentes tipos de peças (contestação, apelação, recursos). Domina estratégias de defesa 
            e sabe criar tanto padrões explicativos quanto sugestões de texto que o candidato escreveria 
            como procurador defendendo efetivamente o caso.""",
            llm=gemini_flash,
            verbose=True,
            allow_delegation=False,
        )
    
    @agent
    def especialista_padrao(self) -> Agent:
        """Agente especializado em geração de padrões de resposta para QUESTÕES PADRÃO."""
        return Agent(
            role="Especialista em Questões Didáticas",
            goal="Gerar padrões de resposta didáticos e sugestões educativas para questões tipo PADRÃO.",
            backstory="""Você é um especialista em educação jurídica com profundo conhecimento pedagógico. 
            Domina a criação de padrões de resposta didáticos que maximizam o aprendizado e sabe elaborar 
            sugestões de resposta que demonstram como o candidato deveria aplicar o conhecimento de forma 
            clara e estruturada.""",
            llm=gemini_flash,
            verbose=True,
            allow_delegation=False,
        )

    # ===================================================================================================== #
    #                                         DEFINIÇÃO DAS TAREFAS                                        #
    # ===================================================================================================== #
    
    @task
    def pesquisar_fundamentos(self) -> Task:
        """
        Tarefa de pesquisa de fundamentos jurídicos atualizados.
        """
        # Configuração da tarefa
        if self.tasks_config and 'pesquisar_fundamentos' in self.tasks_config:
            config_source = self.tasks_config['pesquisar_fundamentos']
        else:
            # Configuração manual de fallback
            config_source = {
                'description': 'Pesquisar fundamentos jurídicos atualizados com base nas questões fornecidas.',
                'expected_output': 'Relatório detalhado com fundamentos jurídicos encontrados.'
            }
        
        return Task(
            config=config_source,
            agent=self.pesquisador_juridico()
        )
    
    @task
    def analisar_jurisprudencia(self) -> Task:
        """
        Tarefa de análise doutrinária e jurisprudencial.
        """
        # Configuração da tarefa
        if self.tasks_config and 'analisar_jurisprudencia' in self.tasks_config:
            config_source = self.tasks_config['analisar_jurisprudencia']
        else:
            # Configuração manual de fallback
            config_source = {
                'description': 'Analisar a jurisprudência e doutrina relacionada às questões.',
                'expected_output': 'Análise estruturada da jurisprudência pertinente.'
            }
        
        return Task(
            config=config_source,
            agent=self.analista_doutrina(),
            context=[self.pesquisar_fundamentos()]
        )
    
    def gerar_resposta_parecer(self) -> ConditionalTask:
        """Task condicional para geração de respostas tipo PARECER."""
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
            - perguntas_com_respostas: cada item com padrao_resposta (explicativo) e sugestao_resposta (formal)
            - padrao_resposta_geral: síntese integradora focada na análise de pareceres
            - Referencias legais específicas para o tipo de consulta
            """,
            condition=self._is_parecer,
            agent=self.especialista_parecer(),
            context=[self.pesquisar_fundamentos()],
            output_pydantic=AnswerCrewOutput
        )
    
    def gerar_resposta_peca(self) -> ConditionalTask:
        """Task condicional para geração de respostas tipo PEÇA."""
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
            - perguntas_com_respostas: cada item com padrao_resposta (estratégico) e sugestao_resposta (processual)
            - padrao_resposta_geral: síntese integradora focada na defesa processual
            - Referencias legais específicas para a estratégia de defesa
            """,
            condition=self._is_peca,
            agent=self.especialista_peca(),
            context=[self.pesquisar_fundamentos()],
            output_pydantic=AnswerCrewOutput
        )
    
    def gerar_resposta_padrao(self) -> ConditionalTask:
        """Task condicional para geração de respostas tipo PADRÃO."""
        return ConditionalTask(
            description="""
            Gere padrões de resposta específicos para questões tipo PADRÃO.
            
            **ESTRUTURA ESPECÍFICA PARA QUESTÃO PADRÃO:**
            
            1. **PADRÃO DE RESPOSTA** (explicativo e didático):
               - Explanação completa dos conceitos jurídicos envolvidos
               - Fundamentação doutrinária e jurisprudencial detalhada
               - Exemplos práticos e aplicação dos institutos
               - Material de estudo estruturado e compreensível
            
            2. **SUGESTÃO DE RESPOSTA** (texto final educativo):
               - Texto que demonstra como o candidato deveria responder
               - Linguagem clara mas tecnicamente precisa
               - Estrutura didática e bem organizada
               - Aplicação prática do conhecimento teórico
            
            **FOCO**: Conhecimento técnico, capacidade didática e aplicação prática.
            """,
            expected_output="""
            JSON seguindo o modelo AnswerCrewOutput com foco em QUESTÃO PADRÃO:
            - perguntas_com_respostas: cada item com padrao_resposta (didático) e sugestao_resposta (educativa)
            - padrao_resposta_geral: síntese integradora focada no aprendizado
            - Referencias legais específicas para o conteúdo técnico
            """,
            condition=self._is_padrao,
            agent=self.especialista_padrao(),
            context=[self.pesquisar_fundamentos()],
            output_pydantic=AnswerCrewOutput
        )

    # ===================================================================================================== #
    #                                       CONFIGURAÇÃO DO CREW                                           #
    # ===================================================================================================== #
    
    @crew
    def crew(self) -> Crew:
        """
        Cria e retorna a crew para geração de padrões de resposta.
        """
        # Obter agentes e tarefas
        agents_list = [
            self.pesquisador_juridico(),
            self.especialista_parecer(),
            self.especialista_peca(),
            self.especialista_padrao()
        ]
        
        # Verificar se os agentes foram criados corretamente
        if not agents_list or any(agent is None for agent in agents_list):
            raise ValueError("Um ou mais agentes não foram inicializados corretamente")
        
        # Lista de tasks (uma base + três condicionais)
        tasks_list = [
            self.pesquisar_fundamentos(),           # Sempre executada
            self.gerar_resposta_parecer(),          # Só se tipo_questao == "parecer"
            self.gerar_resposta_peca(),             # Só se tipo_questao == "peca"
            self.gerar_resposta_padrao()            # Só se tipo_questao == "padrao" (default)
        ]
        
        return Crew(
            agents=agents_list,
            tasks=tasks_list,
            verbose=True,
            process=Process.sequential,
        ) 