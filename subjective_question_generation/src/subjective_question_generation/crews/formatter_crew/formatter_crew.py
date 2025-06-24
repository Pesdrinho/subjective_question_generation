from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.tasks.conditional_task import ConditionalTask
from crewai.tasks.task_output import TaskOutput
import os
import json
import yaml
from datetime import datetime
from ...llms import gemini_flash_thinking, gemini_flash, gemini_flash, gpt4_1_nano
from ...models.crew_outputs import AnswerCrewOutput, FormatterCrewOutput
from ...models.final_output import QuestaoJuridica
from ...models.base import QuesitosFixos, QuesitoCriterio
from typing import Dict, Any, List, Optional

@CrewBase
class FormatterCrew:
    """
    Crew responsável pela formatação final e estruturação completa da questão jurídica.
    
    Utiliza Conditional Tasks para aplicar critérios de avaliação específicos por tipo:
    - PARECER: 6 quesitos formais + critérios de cobertura específicos
    - PECA: Critérios de defesa processual + estratégia jurídica
    - PADRAO: Critérios didáticos + conhecimento técnico
    """
    
    # Configurações dos agentes e tarefas via YAML
    agents_config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config/agents.yaml')
    tasks_config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config/tasks.yaml')
    
    def __init__(self):
        """Inicializa a FormatterCrew."""
        super().__init__()
        
        # Carregar configurações YAML
        self.agents_config = self._load_yaml_config(self.agents_config_path)
        self.tasks_config = self._load_yaml_config(self.tasks_config_path)
    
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
            # Verificar através dos inputs do crew
            if hasattr(self, 'crew_inputs') and 'tipo_questao' in self.crew_inputs:
                return self.crew_inputs['tipo_questao'].lower() == 'parecer'
            
            # Verificar através do contexto
            if hasattr(output, 'raw') and isinstance(output.raw, dict):
                if 'tipo_questao' in output.raw:
                    return output.raw['tipo_questao'].lower() == 'parecer'
                question_data = output.raw.get('question_data', {})
                return question_data.get('tipo_questao', '').lower() == 'parecer'
            
            return False
        except Exception:
            return False
    
    def _is_peca(self, output: TaskOutput) -> bool:
        """Verifica se o tipo de questão é PEÇA."""
        try:
            if hasattr(self, 'crew_inputs') and 'tipo_questao' in self.crew_inputs:
                return self.crew_inputs['tipo_questao'].lower() == 'peca'
            
            if hasattr(output, 'raw') and isinstance(output.raw, dict):
                if 'tipo_questao' in output.raw:
                    return output.raw['tipo_questao'].lower() == 'peca'
                question_data = output.raw.get('question_data', {})
                return question_data.get('tipo_questao', '').lower() == 'peca'
            
            return False
        except Exception:
            return False
    
    def _is_padrao(self, output: TaskOutput) -> bool:
        """Verifica se o tipo de questão é PADRÃO."""
        try:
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
            
            return True  # Default para PADRAO
        except Exception:
            return True

    # ===================================================================================================== #
    #                                         DEFINIÇÃO DOS AGENTES                                        #
    # ===================================================================================================== #
    
    @agent
    def organizador_estrutural(self) -> Agent:
        """
        Agente responsável por organizar e estruturar os dados da questão.
        Especialista em organização de informações jurídicas.
        """
        # Configuração do agente
        if self.agents_config and 'organizador_estrutural' in self.agents_config:
            config_source = self.agents_config['organizador_estrutural']
        else:
            # Configuração manual de fallback
            config_source = {
                'role': 'Organizador Estrutural',
                'goal': 'Organizar e estruturar os dados da questão jurídica.',
                'backstory': 'Você é um especialista em organização de informações jurídicas.'
            }
        
        return Agent(
            config=config_source,
            llm=gpt4_1_nano,
            verbose=True,
            allow_delegation=False,
        )
    
    @agent
    def especialista_quesitos_parecer(self) -> Agent:
        """Agente especializado em quesitos para PARECERES."""
        return Agent(
            role="Especialista em Quesitos para Pareceres",
            goal="Gerar os 6 quesitos formais específicos para questões tipo PARECER.",
            backstory="""Você é um especialista em avaliação de pareceres jurídicos com vasta experiência 
            em bancas examinadoras. Domina os 6 quesitos formais obrigatórios para pareceres:
            
            1. **Argumentação**: Capacidade de construir argumentos jurídicos sólidos e coerentes
            2. **Raciocínio**: Articulação lógica do pensamento jurídico
            3. **Comunicação**: Clareza e precisão na exposição oral/escrita
            4. **Vernáculo**: Correção no uso da língua portuguesa
            5. **Linguagem Jurídica**: Precisão na terminologia técnica
            6. **Cobertura de Conteúdo**: Abrangência dos pontos essenciais do parecer
            
            Seus critérios focam na capacidade de análise jurídica, fundamentação sólida 
            e apresentação formal adequada para órgãos consultantes.""",
            llm=gemini_flash_thinking,
            verbose=True,
            allow_delegation=False,
        )
    
    @agent
    def especialista_quesitos_peca(self) -> Agent:
        """Agente especializado em quesitos para PEÇAS PROCESSUAIS."""
        return Agent(
            role="Especialista em Quesitos para Peças Processuais",
            goal="Gerar quesitos específicos focados em estratégia e defesa processual.",
            backstory="""Você é um especialista em avaliação de peças processuais com ampla experiência 
            em defesa jurídica. Seus quesitos focam na:
            
            - **Estratégia Processual**: Adequação da estratégia de defesa ao caso
            - **Argumentação Jurídica**: Solidez dos fundamentos processuais e materiais
            - **Técnica de Peticionamento**: Domínio da técnica de elaboração de peças
            - **Cobertura Defensiva**: Abrangência dos pontos essenciais para a defesa
            - **Fundamentação Legal**: Adequação das bases legais à estratégia
            
            Seus critérios medem a eficácia da defesa e a competência processual do candidato.""",
            llm=gemini_flash,
            verbose=True,
            allow_delegation=False,
        )
    
    @agent
    def especialista_quesitos_padrao(self) -> Agent:
        """Agente especializado em quesitos para QUESTÕES PADRÃO."""
        return Agent(
            role="Especialista em Quesitos Didáticos",
            goal="Gerar quesitos focados em conhecimento técnico e capacidade didática.",
            backstory="""Você é um especialista em avaliação educacional jurídica com profundo 
            conhecimento pedagógico. Seus quesitos focam na:
            
            - **Conhecimento Técnico**: Domínio dos conceitos e institutos jurídicos
            - **Aplicação Prática**: Capacidade de aplicar teoria na prática
            - **Clareza Didática**: Habilidade de explicar conceitos de forma clara
            - **Cobertura Temática**: Abrangência dos tópicos essenciais da disciplina
            - **Atualização Jurídica**: Conhecimento de mudanças recentes na área
            
            Seus critérios medem tanto o conhecimento quanto a capacidade de transmiti-lo.""",
            llm=gemini_flash,
            verbose=True,
            allow_delegation=False,
        )
    
    @agent
    def formatador_final(self) -> Agent:
        """
        Agente responsável pela formatação final da questão completa.
        Especialista em apresentação e estruturação de questões jurídicas.
        """
        # Configuração do agente
        if self.agents_config and 'formatador_final' in self.agents_config:
            config_source = self.agents_config['formatador_final']
        else:
            # Configuração manual de fallback
            config_source = {
                'role': 'Formatador Final',
                'goal': 'Realizar a formatação final da questão jurídica completa.',
                'backstory': 'Você é um especialista em apresentação e estruturação de questões jurídicas.'
            }
        
        return Agent(
            config=config_source,
            llm=gemini_flash,
            verbose=True,
            allow_delegation=False,
        )
    
    # ===================================================================================================== #
    #                                         DEFINIÇÃO DAS TAREFAS                                        #
    # ===================================================================================================== #
    
    @task
    def organizar_dados_questao(self) -> Task:
        """
        Tarefa de organização e estruturação dos dados da questão.
        """
        # Configuração da tarefa
        if self.tasks_config and 'organizar_dados_questao' in self.tasks_config:
            config_source = self.tasks_config['organizar_dados_questao']
        else:
            # Configuração manual de fallback
            config_source = {
                'description': 'Organizar e estruturar os dados da questão jurídica.',
                'expected_output': 'Dados organizados e estruturados da questão.'
            }
        
        return Task(
            config=config_source,
            agent=self.organizador_estrutural()
        )
    
    def gerar_quesitos_parecer(self) -> ConditionalTask:
        """Task condicional para geração de quesitos específicos para PARECER."""
        return ConditionalTask(
            description="""
            Gere os 6 QUESITOS FORMAIS obrigatórios para questões tipo PARECER.
            
            **QUESITOS FORMAIS OBRIGATÓRIOS (conceitos 0-4):**
            
            1. **ARGUMENTAÇÃO**: Capacidade de construir argumentos jurídicos sólidos
               - Conceito 0: Argumentação inexistente ou totalmente inadequada
               - Conceito 1: Argumentos básicos mas com graves falhas lógicas
               - Conceito 2: Argumentação razoável com algumas inconsistências
               - Conceito 3: Argumentação sólida com fundamentação adequada
               - Conceito 4: Argumentação exemplar, lógica e persuasiva
            
            2. **RACIOCÍNIO**: Articulação lógica do pensamento jurídico
               - Conceito 0: Ausência de raciocínio lógico identificável
               - Conceito 1: Raciocínio básico com falhas significativas
               - Conceito 2: Raciocínio adequado com algumas lacunas
               - Conceito 3: Raciocínio bem estruturado e coerente
               - Conceito 4: Raciocínio exemplar, sistemático e preciso
            
            3. **COMUNICAÇÃO**: Clareza e precisão na exposição
               - Conceito 0: Comunicação incompreensível ou inexistente
               - Conceito 1: Comunicação básica com dificuldades de compreensão
               - Conceito 2: Comunicação adequada mas com algumas falhas
               - Conceito 3: Comunicação clara e bem estruturada
               - Conceito 4: Comunicação exemplar, fluida e persuasiva
            
            4. **VERNÁCULO**: Correção no uso da língua portuguesa
               - Conceito 0: Erros graves que comprometem a compreensão
               - Conceito 1: Múltiplos erros gramaticais e ortográficos
               - Conceito 2: Alguns erros que não prejudicam significativamente
               - Conceito 3: Uso correto com eventuais deslizes menores
               - Conceito 4: Domínio exemplar da língua portuguesa
            
            5. **LINGUAGEM JURÍDICA**: Precisão na terminologia técnica
               - Conceito 0: Uso inadequado ou ausente de terminologia jurídica
               - Conceito 1: Terminologia básica com imprecisões significativas
               - Conceito 2: Uso adequado com algumas imprecisões
               - Conceito 3: Terminologia precisa e adequada ao contexto
               - Conceito 4: Domínio exemplar da linguagem jurídica técnica
            
            6. **COBERTURA DE CONTEÚDO**: Abrangência dos pontos essenciais
               - Conceito 0: Não aborda os pontos essenciais do parecer
               - Conceito 1: Cobertura mínima dos pontos principais
               - Conceito 2: Cobertura adequada mas com algumas omissões
               - Conceito 3: Cobertura abrangente dos pontos essenciais
               - Conceito 4: Cobertura exemplar e sistemática de todos os aspectos
            """,
            expected_output="""
            Estrutura JSON com os 6 quesitos formais para PARECER:
            - Cada quesito com 5 conceitos (0-4) detalhadamente descritos
            - Foco na capacidade de análise jurídica e redação formal
            - Critérios apropriados para consultas a órgãos públicos
            """,
            condition=self._is_parecer,
            agent=self.especialista_quesitos_parecer(),
            context=[self.organizar_dados_questao()]
        )
    
    def gerar_quesitos_peca(self) -> ConditionalTask:
        """Task condicional para geração de quesitos específicos para PEÇA."""
        return ConditionalTask(
            description="""
            Gere quesitos específicos para questões tipo PEÇA PROCESSUAL focados em 
            estratégia de defesa e competência processual.
            
            **QUESITOS ESPECÍFICOS PARA PEÇA (conceitos 0-4):**
            
            1. **ESTRATÉGIA PROCESSUAL**: Adequação da estratégia ao caso
            2. **ARGUMENTAÇÃO JURÍDICA**: Solidez dos fundamentos legais
            3. **TÉCNICA DE PETICIONAMENTO**: Domínio da técnica processual
            4. **COBERTURA DEFENSIVA**: Abrangência dos pontos de defesa
            5. **FUNDAMENTAÇÃO LEGAL**: Adequação das bases normativas
            
            Além dos quesitos fixos padrão (Argumentação, Raciocínio, Comunicação, 
            Vernáculo, Linguagem Jurídica).
            
            **FOCO**: Eficácia da defesa processual e competência técnica.
            """,
            expected_output="""
            Estrutura JSON com quesitos específicos para PEÇA:
            - 5 quesitos específicos + quesitos fixos padrão
            - Cada conceito (0-4) focado na defesa processual
            - Critérios de cobertura baseados na estratégia de defesa
            """,
            condition=self._is_peca,
            agent=self.especialista_quesitos_peca(),
            context=[self.organizar_dados_questao()]
        )
    
    def gerar_quesitos_padrao(self) -> ConditionalTask:
        """Task condicional para geração de quesitos específicos para QUESTÃO PADRÃO."""
        return ConditionalTask(
            description="""
            Gere quesitos específicos para questões tipo PADRÃO focados em 
            conhecimento técnico e capacidade didática.
            
            **QUESITOS ESPECÍFICOS PARA QUESTÃO PADRÃO (conceitos 0-4):**
            
            1. **CONHECIMENTO TÉCNICO**: Domínio dos conceitos jurídicos
            2. **APLICAÇÃO PRÁTICA**: Capacidade de aplicar teoria na prática
            3. **CLAREZA DIDÁTICA**: Habilidade de explicar conceitos
            4. **COBERTURA TEMÁTICA**: Abrangência dos tópicos essenciais
            5. **ATUALIZAÇÃO JURÍDICA**: Conhecimento de mudanças recentes
            
            Além dos quesitos fixos padrão (Argumentação, Raciocínio, Comunicação, 
            Vernáculo, Linguagem Jurídica).
            
            **FOCO**: Conhecimento jurídico e capacidade de transmissão.
            """,
            expected_output="""
            Estrutura JSON com quesitos específicos para QUESTÃO PADRÃO:
            - 5 quesitos específicos + quesitos fixos padrão
            - Cada conceito (0-4) focado no conhecimento técnico
            - Critérios de cobertura baseados nos tópicos da disciplina
            """,
            condition=self._is_padrao,
            agent=self.especialista_quesitos_padrao(),
            context=[self.organizar_dados_questao()]
        )
    
    @task
    def finalizar_questao_estruturada(self) -> Task:
        """
        Tarefa de formatação final da questão no modelo QuestaoJuridica.
        """
        # Configuração da tarefa
        if self.tasks_config and 'finalizar_questao_estruturada' in self.tasks_config:
            config_source = self.tasks_config['finalizar_questao_estruturada']
        else:
            # Configuração manual de fallback
            config_source = {
                'description': 'Realizar a formatação final da questão no modelo QuestaoJuridica.',
                'expected_output': 'Questão jurídica completa no formato QuestaoJuridica.'
            }
        
        return Task(
            config=config_source,
            agent=self.formatador_final(),
            context=[
                self.organizar_dados_questao(),
                self.gerar_quesitos_parecer(),
                self.gerar_quesitos_peca(),
                self.gerar_quesitos_padrao()
            ],
            output_pydantic=QuestaoJuridica
        )
    
    # ===================================================================================================== #
    #                                       CONFIGURAÇÃO DO CREW                                           #
    # ===================================================================================================== #
    
    @crew
    def crew(self) -> Crew:
        """
        Cria e retorna a crew para formatação da questão jurídica.
        """
        # Obter agentes e tarefas
        agents_list = [
            self.organizador_estrutural(),
            self.especialista_quesitos_parecer(),
            self.especialista_quesitos_peca(),
            self.especialista_quesitos_padrao(),
            self.formatador_final()
        ]
        
        # Lista de tasks (uma base + três condicionais + uma final)
        tasks_list = [
            self.organizar_dados_questao(),         # Sempre executada
            self.gerar_quesitos_parecer(),          # Só se tipo_questao == "parecer"
            self.gerar_quesitos_peca(),             # Só se tipo_questao == "peca" 
            self.gerar_quesitos_padrao(),           # Só se tipo_questao == "padrao" (default)
            self.finalizar_questao_estruturada()   # Sempre executada (final)
        ]
        
        return Crew(
            agents=agents_list,
            tasks=tasks_list,
            verbose=True,
            process=Process.sequential,
        ) 