# 🎯 **MIGRAÇÃO CREWAI → LANGGRAPH: PLANO COMPLETO DE IMPLEMENTAÇÃO**

## 📋 **RESUMO EXECUTIVO**

**OBJETIVO PRINCIPAL:** Migrar sistema de geração de questões jurídicas de CrewAI Crews para LangGraph agents/chains, mantendo CrewAI Flows como orquestrador, com reestruturação completa do repositório e sistema de logs aprimorado.

**ESCOPO DA MUDANÇA:**
- ✅ **Migração:** CrewAI Crews → LangGraph Agents/Chains 
- ✅ **Preservação:** CrewAI Flows (interface `@start()`, `@listen()`, `Flow.kickoff()`)
- ✅ **Reestruturação:** Pasta src para raiz do projeto
- ✅ **Logging:** Sistema JSON estruturado com persistência em `debug_logs/`
- ✅ **Unificação:** UMA função `run_flow` como ponto único de execução
- ✅ **Preservação:** Modelos Pydantic e sistema question_config INTOCADOS

**ARQUITETURA ATUAL vs NOVA:**
```
ANTES: api.py → FlowManager → QuestaoFlow → QuestionCrew/AnswerCrew
DEPOIS: api.py → run_flow() → FlowManager → QuestaoFlow → LangGraph Agents
```

---

## 🗂️ **FASE 1: REESTRUTURAÇÃO DO REPOSITÓRIO**

### **1.1 PROBLEMA ATUAL**
```
subjective_question_generation/
├── subjective_question_generation/  ← PASTA DUPLICADA (PROBLEMA)
│   ├── src/
│   │   └── subjective_question_generation/
│   │       ├── api.py
│   │       ├── main.py
│   │       ├── run.py
│   │       └── [todos os módulos]
│   ├── requirements.txt
│   └── Dockerfile
```

### **1.2 SOLUÇÃO: NOVA ESTRUTURA**
```
subjective_question_generation/
├── src/  ← MOVIDO PARA RAIZ
│   └── subjective_question_generation/
│       ├── api.py
│       ├── main.py
│       ├── run.py
│       ├── flow_executor.py ← NOVO (função run_flow)
│       ├── models/ ← MANTIDO EXATO
│       ├── question_config/ ← MANTIDO EXATO
│       ├── langgraph_agents/ ← NOVO (substitui crews/)
│       ├── flow/ ← MANTIDO (interface CrewAI Flows)
│       ├── logging/ ← APRIMORADO
│       └── utils/ ← MANTIDO
├── debug_logs/ ← NOVO (logs JSON)
├── requirements.txt ← ATUALIZADO
└── Dockerfile ← ATUALIZADO
```

### **1.3 COMANDOS DE REESTRUTURAÇÃO**
```bash
# 1. Criar pasta debug_logs na raiz
mkdir debug_logs

# 2. Mover src para raiz (se ainda não foi feito)
# CUIDADO: Verificar se já não está na estrutura correta
mv subjective_question_generation/src/ ./

# 3. Remover pasta duplicada (APENAS se existir)
rm -rf subjective_question_generation/subjective_question_generation/

# 4. Criar nova pasta langgraph_agents
mkdir src/subjective_question_generation/langgraph_agents
mkdir src/subjective_question_generation/langgraph_agents/config
```

### **1.4 ARQUIVOS PYTHON AFETADOS POR MUDANÇA DE IMPORTS**
Estes arquivos precisarão ter imports atualizados se a estrutura de pastas mudar:
- `src/subjective_question_generation/api.py` (linhas 17-21)
- `src/subjective_question_generation/main.py` (linhas 11-12)
- `src/subjective_question_generation/run.py` (linhas 15-16)
- `src/subjective_question_generation/flow/flow_manager.py` (linhas 9-11)
- `src/subjective_question_generation/flow/questao_flow.py` (linhas 15-25)

---

## 📝 **FASE 2: SISTEMA DE LOGGING APRIMORADO**

### **2.1 OBJETIVO**
Criar sistema de logging JSON estruturado que salva logs tanto no terminal quanto em arquivos com timestamp, organizados na pasta `debug_logs/`.

### **2.2 ARQUIVOS A SEREM CRIADOS**

#### **2.2.1 `src/subjective_question_generation/logging/json_logger.py`**
```python
"""
Logger JSON estruturado para LangGraph workflows.
Salva logs tanto no terminal quanto em arquivos com data.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict

@dataclass
class LogEntry:
    """Estrutura padronizada de entrada de log."""
    timestamp: str
    level: str
    component: str
    function: str
    message: str
    data: Optional[Dict[str, Any]] = None
    execution_id: Optional[str] = None
    step_id: Optional[str] = None

class JSONFlowLogger:
    """Logger JSON estruturado para fluxos LangGraph."""
    
    def __init__(self, component_name: str = "langgraph_flow"):
        self.component = component_name
        self.execution_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        self.log_file = self._setup_log_file()
        self.console_logger = self._setup_console_logger()
        self.step_counter = 0
        
        # Log inicial
        self.log_step("logger_init", f"JSONFlowLogger inicializado para {component_name}")
    
    def _setup_log_file(self) -> Path:
        """Cria arquivo de log com timestamp no nome."""
        log_dir = Path("debug_logs")
        log_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = log_dir / f"langgraph_execution_{timestamp}.json"
        
        # Criar arquivo inicial
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump({
                "execution_start": datetime.now().isoformat(),
                "component": self.component,
                "execution_id": self.execution_id,
                "entries": []
            }, f, indent=2, ensure_ascii=False)
        
        return log_file
    
    def _setup_console_logger(self) -> logging.Logger:
        """Configura logger para console."""
        logger = logging.getLogger(f"{self.component}_{self.execution_id}")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def log_step(self, step: str, message: str, data: Optional[Dict[str, Any]] = None, level: str = "INFO"):
        """
        Registra um passo do fluxo.
        
        Args:
            step: Nome/ID do passo
            message: Mensagem descritiva
            data: Dados adicionais (serão convertidos para JSON)
            level: Nível do log (INFO, ERROR, WARNING, DEBUG)
        """
        self.step_counter += 1
        
        # Criar entrada de log
        entry = LogEntry(
            timestamp=datetime.now().isoformat(),
            level=level,
            component=self.component,
            function=step,
            message=message,
            data=data,
            execution_id=self.execution_id,
            step_id=f"{step}_{self.step_counter}"
        )
        
        # Log no console
        console_msg = f"[{step}] {message}"
        if data:
            console_msg += f" | Data: {json.dumps(data, default=str, ensure_ascii=False)[:200]}..."
        
        getattr(self.console_logger, level.lower())(console_msg)
        
        # Salvar no arquivo JSON
        self._append_to_file(entry)
    
    def _append_to_file(self, entry: LogEntry):
        """Adiciona entrada ao arquivo JSON."""
        try:
            # Ler arquivo existente
            with open(self.log_file, 'r', encoding='utf-8') as f:
                log_data = json.load(f)
            
            # Adicionar nova entrada
            log_data["entries"].append(asdict(entry))
            log_data["last_updated"] = datetime.now().isoformat()
            log_data["total_steps"] = len(log_data["entries"])
            
            # Escrever de volta
            with open(self.log_file, 'w', encoding='utf-8') as f:
                json.dump(log_data, f, indent=2, ensure_ascii=False, default=str)
                
        except Exception as e:
            self.console_logger.error(f"Erro ao salvar log: {e}")
    
    def info(self, message: str, data: Optional[Dict[str, Any]] = None):
        """Log de informação."""
        self.log_step("info", message, data, "INFO")
    
    def error(self, message: str, data: Optional[Dict[str, Any]] = None):
        """Log de erro."""
        self.log_step("error", message, data, "ERROR")
    
    def warning(self, message: str, data: Optional[Dict[str, Any]] = None):
        """Log de warning."""
        self.log_step("warning", message, data, "WARNING")
    
    def debug(self, message: str, data: Optional[Dict[str, Any]] = None):
        """Log de debug."""
        self.log_step("debug", message, data, "DEBUG")
```

#### **2.2.2 `src/subjective_question_generation/logging/log_manager.py`**
```python
"""
Gerenciador centralizado de logs para o sistema.
"""

from typing import Dict, Any, Optional
from .json_logger import JSONFlowLogger
from .flow_logger import FlowLogger

class LogManager:
    """Gerenciador centralizado de logging."""
    
    _instances: Dict[str, JSONFlowLogger] = {}
    
    @classmethod
    def get_logger(cls, component_name: str) -> JSONFlowLogger:
        """
        Obtém ou cria logger para componente específico.
        
        Args:
            component_name: Nome do componente
            
        Returns:
            JSONFlowLogger configurado
        """
        if component_name not in cls._instances:
            cls._instances[component_name] = JSONFlowLogger(component_name)
        return cls._instances[component_name]
    
    @classmethod
    def get_legacy_logger(cls, component_name: str = "flow_logger") -> FlowLogger:
        """
        Obtém logger legado para compatibilidade.
        
        Args:
            component_name: Nome do componente
            
        Returns:
            FlowLogger legado
        """
        return FlowLogger(component_name)
```

### **2.3 MODIFICAÇÕES EM ARQUIVOS EXISTENTES**

#### **2.3.1 `src/subjective_question_generation/logging/__init__.py`**
Atualizar para incluir novos loggers:
```python
"""
Sistema de Logging Estruturado para o Gerador de Questões Jurídicas.

Este módulo fornece logging avançado com rastreamento de estado,
métricas de performance e salvamento de dados intermediários.
"""

from .flow_logger import FlowLogger
from .json_logger import JSONFlowLogger, LogEntry
from .log_manager import LogManager

__all__ = [
    "FlowLogger",
    "JSONFlowLogger", 
    "LogEntry",
    "LogManager"
]
```

### **2.4 PONTOS ESPECÍFICOS DE MODIFICAÇÃO**

#### **2.4.1 Em `questao_flow.py`**
Substituir linhas específicas que fazem logging:

**LINHA 95:** 
```python
# ANTES:
self.logger.info(f"🚀 INICIANDO FLUXO COM PROMPTS DINÂMICOS")

# DEPOIS:
self.json_logger.log_step("initialize_flow", "🚀 INICIANDO FLUXO COM PROMPTS DINÂMICOS", {
    "disciplina": inputs.get('disciplina', 'N/A'),
    "tipo_questao": inputs.get('tipo_questao', 'N/A'),
    "tipo_peca": inputs.get('tipo_peca')
})
```

**LINHA 123:**
```python
# ANTES:
self.logger.info("Iniciando execução da QuestionCrew")

# DEPOIS:
self.json_logger.log_step("question_crew_start", "Iniciando execução da Question Agent")
```

**LINHA 135:**
```python
# ANTES:
self.logger.info("QuestionCrew concluída. Processando resultado...")

# DEPOIS:
self.json_logger.log_step("question_crew_complete", "Question Agent concluída", {
    "output_type": type(output).__name__,
    "json_length": len(json_limpo)
})
```

---

## ⚡ **FASE 3: MIGRAÇÃO CREWAI → LANGGRAPH**

### **3.1 ARQUITETURA NOVA**

```
ANTES:                           DEPOIS:
crews/                          langgraph_agents/
├── question_crew/              ├── question_agent.py
│   └── question_crew.py   →    ├── answer_agent.py
├── answer_crew/                ├── state_models.py
│   └── answer_crew.py     →    ├── agent_factory.py
└── __init__.py                 └── config/
                                   ├── agent_configs.py
                                   └── tools_config.py
```

### **3.2 ARQUIVOS A SEREM CRIADOS**

#### **3.2.1 `src/subjective_question_generation/langgraph_agents/__init__.py`**
```python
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
```

#### **3.2.2 `src/subjective_question_generation/langgraph_agents/state_models.py`**
```python
"""
Modelos de estado para LangGraph.
Mantém compatibilidade total com modelos Pydantic existentes.
"""

from typing import TypedDict, Annotated, List, Dict, Any, Optional
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage

# Imports dos modelos existentes (PRESERVADOS EXATOS)
from ..models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput
from ..models.base import TipoQuestao, TipoPeca

class LangGraphState(TypedDict):
    """
    Estado do LangGraph mantendo compatibilidade com modelos Pydantic existentes.
    
    CRÍTICO: Todos os campos que correspondem aos outputs das crews antigas
    devem manter EXATAMENTE os mesmos tipos Pydantic.
    """
    # Dados de entrada (FlowInput preservado)
    disciplina: str
    tipo_questao: TipoQuestao  # ← MANTIDO EXATO
    tipo_peca: Optional[TipoPeca]        # ← MANTIDO EXATO
    numero_perguntas: int
    environment: str
    
    # Mensagens LangGraph
    messages: Annotated[List[BaseMessage], add_messages]
    
    # Outputs das "crews" (agora agents) - MANTIDOS EXATOS
    question_output: Optional[QuestionCrewOutput]  # ← MANTIDO EXATO
    answer_output: Optional[AnswerCrewOutput]      # ← MANTIDO EXATO
    
    # Prompts selecionados (preservando question_config)
    prompts_selecionados: Dict[str, str]
    
    # Estado do fluxo
    current_step: str
    quesitos_variaveis: List[Dict[str, str]]
    
    # Metadados de execução
    execution_id: str
    step_count: int
    tempo_inicio: float
```

#### **3.2.3 `src/subjective_question_generation/langgraph_agents/question_agent.py`**
```python
"""
Agente LangGraph que substitui QuestionCrew.
Mantém EXATAMENTE a mesma interface e outputs.
"""

from typing import Dict, Any, List
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser
from pydantic import ValidationError
import json
import re

# Imports preservados exatos
from ..models.crew_outputs import QuestionCrewOutput  # ← MANTIDO EXATO
from ..question_config.simple_prompt_selector import simple_prompt_selector  # ← MANTIDO EXATO
from ..tools import WebSearchTool  # ← MANTIDO EXATO
from ..utils.llms import gemini_flash  # ← MANTIDO EXATO
from .state_models import LangGraphState

class QuestionAgent:
    """
    Agente LangGraph que substitui QuestionCrew.
    
    OBJETIVO: Manter EXATAMENTE a mesma funcionalidade e outputs
    da QuestionCrew original, mas usando LangGraph internamente.
    """
    
    def __init__(self):
        # Usar mesmo LLM da crew original
        self.llm = gemini_flash  # Mantém mesmo modelo
        self.tools = [WebSearchTool()]  # Mantém mesmas tools
        self.parser = JsonOutputParser()
        
    def create_agent_node(self):
        """
        Cria o node do agente para o StateGraph.
        
        Este node deve produzir EXATAMENTE o mesmo output
        que QuestionCrew.crew().kickoff() produzia.
        """
        
        def question_agent_node(state: LangGraphState) -> Dict[str, Any]:
            try:
                # Obter prompt dinâmico (PRESERVANDO question_config EXATO)
                prompt_dinamico = simple_prompt_selector.obter_prompts_para_crews(
                    tipo_questao=state["tipo_questao"],
                    tipo_peca=state["tipo_peca"]
                )["question_crew_prompt"]
                
                # Criar mensagens exatamente como a crew fazia
                system_message = SystemMessage(content=prompt_dinamico)
                human_message = HumanMessage(content=f"""
                CONTEXTO:
                Disciplina: {state['disciplina']}
                Tipo de Questão: {state['tipo_questao'].value}
                Tipo de Peça: {state['tipo_peca'].value if state['tipo_peca'] else 'N/A'}
                
                Utilize ferramentas de pesquisa para garantir atualidade e precisão jurídica.
                
                **FORMATO DE SAÍDA OBRIGATÓRIO:**
                ```json
                {{
                  "disciplina": "string - disciplina jurídica",
                  "texto_apoio": "string - conteúdo contextual (800-1200 palavras)",
                  "tipo_texto_apoio": "string - tipo do conteúdo gerado",
                  "perguntas": ["array de strings - perguntas estruturadas"],
                  "topicos_avaliacao": [
                    {{
                      "topico_principal": "string - nome do tópico principal",
                      "subtopicos": ["array de strings - subtópicos relacionados"],
                      "relevancia": "string - alta/média/baixa"
                    }}
                  ]
                }}
                ```
                
                IMPORTANTE: Retorne APENAS o JSON, sem formatação markdown ou texto extra.
                """)
                
                messages = [system_message, human_message]
                
                # Executar LLM com tools (igual à crew)
                llm_with_tools = self.llm.bind_tools(self.tools)
                response = llm_with_tools.invoke(messages)
                
                # Processar resposta igual à crew
                raw_content = response.content
                
                # Limpar JSON igual ao método da crew
                json_limpo = self._limpar_json(raw_content)
                
                # Parse para QuestionCrewOutput (MANTIDO EXATO)
                try:
                    parsed_data = json.loads(json_limpo)
                    question_output = QuestionCrewOutput(**parsed_data)
                except (json.JSONDecodeError, ValidationError) as e:
                    # Fallback igual à crew original
                    question_output = QuestionCrewOutput(
                        disciplina=state['disciplina'],
                        texto_apoio="Erro na geração do texto de apoio",
                        tipo_texto_apoio="erro",
                        perguntas=["Pergunta não gerada devido a erro"],
                        topicos_avaliacao=[]
                    )
                
                # Retornar no formato esperado pelo QuestaoFlow
                return {
                    "question_output": question_output,  # ← EXATO MESMO FORMATO
                    "messages": state["messages"] + [response],
                    "current_step": "question_completed",
                    "step_count": state["step_count"] + 1
                }
                
            except Exception as e:
                # Log de erro e fallback
                return {
                    "question_output": QuestionCrewOutput(
                        disciplina=state['disciplina'],
                        texto_apoio=f"Erro na execução: {str(e)}",
                        tipo_texto_apoio="erro",
                        perguntas=["Erro na geração"],
                        topicos_avaliacao=[]
                    ),
                    "messages": state["messages"],
                    "current_step": "question_error",
                    "step_count": state["step_count"] + 1
                }
            
        return question_agent_node
    
    def _limpar_json(self, raw_json: str) -> str:
        """
        Limpa o JSON retornado pela LLM (IGUAL ao método original).
        
        CRÍTICO: Este método deve ser IDÊNTICO ao usado em questao_flow.py
        """
        # Remover markdown code blocks
        json_str = re.sub(r'```json\s*|\s*```', '', raw_json)
        
        # Remover linhas em branco no início e fim
        json_str = json_str.strip()
        
        # Remover caracteres invisíveis
        json_str = json_str.replace('\u200b', '')
        
        # Remover BOM se presente
        if json_str.startswith('\ufeff'):
            json_str = json_str[1:]
        
        return json_str
```

#### **3.2.4 `src/subjective_question_generation/langgraph_agents/answer_agent.py`**
```python
"""
Agente LangGraph que substitui AnswerCrew.
Mantém EXATAMENTE a mesma interface e outputs.
"""

from typing import Dict, Any
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import JsonOutputParser
from pydantic import ValidationError
import json
import re

# Imports preservados exatos
from ..models.crew_outputs import AnswerCrewOutput  # ← MANTIDO EXATO
from ..utils.llms import gpt4o_mini  # ← MANTIDO EXATO
from ..tools import WebSearchTool  # ← MANTIDO EXATO
from .state_models import LangGraphState

class AnswerAgent:
    """
    Agente LangGraph que substitui AnswerCrew.
    
    OBJETIVO: Manter EXATAMENTE a mesma funcionalidade e outputs
    da AnswerCrew original, mas usando LangGraph internamente.
    """
    
    def __init__(self):
        # Usar mesmo LLM da crew original
        self.llm = gpt4o_mini  # Mantém mesmo modelo
        self.tools = [WebSearchTool()]  # Mantém mesmas tools
        self.parser = JsonOutputParser()
        
    def create_agent_node(self):
        """
        Cria o node do agente para o StateGraph.
        
        Este node deve produzir EXATAMENTE o mesmo output
        que AnswerCrew.crew().kickoff() produzia.
        """
        
        def answer_agent_node(state: LangGraphState) -> Dict[str, Any]:
            try:
                # Usar question_output EXATO do estado
                question_output = state["question_output"]  # ← QuestionCrewOutput
                
                if not question_output:
                    raise ValueError("question_output não encontrado no estado")
                
                # Obter prompt dinâmico (PRESERVANDO question_config)
                prompt_dinamico = state["prompts_selecionados"]["answer_crew_prompt"]
                
                # Serializar question_output igual à crew
                question_data = question_output.model_dump(mode='json')
                
                # Criar mensagens igual à crew
                system_message = SystemMessage(content=prompt_dinamico)
                human_message = HumanMessage(content=f"""
                DADOS DA QUESTÃO:
                Disciplina: {state['disciplina']}
                Tipo de Questão: {state['tipo_questao'].value}
                Tipo de Peça: {state['tipo_peca'].value if state['tipo_peca'] else 'N/A'}
                
                OUTPUT DA QUESTION CREW:
                {json.dumps(question_data, indent=2, ensure_ascii=False)}
                
                **FORMATO DE SAÍDA OBRIGATÓRIO:**
                ```json
                {{
                  "padrao_resposta": "string - padrão de resposta completo e estruturado"
                }}
                ```
                
                IMPORTANTE: Retorne APENAS o JSON, sem formatação markdown ou texto extra.
                """)
                
                messages = [system_message, human_message]
                
                # Executar LLM com tools (igual à crew)
                llm_with_tools = self.llm.bind_tools(self.tools)
                response = llm_with_tools.invoke(messages)
                
                # Processar resposta igual à crew
                raw_content = response.content
                
                # Limpar JSON igual ao método da crew
                json_limpo = self._limpar_json(raw_content)
                
                # Parse para AnswerCrewOutput (MANTIDO EXATO)
                try:
                    parsed_data = json.loads(json_limpo)
                    answer_output = AnswerCrewOutput(**parsed_data)
                except (json.JSONDecodeError, ValidationError) as e:
                    # Fallback igual à crew original
                    answer_output = AnswerCrewOutput(
                        padrao_resposta="Erro na geração do padrão de resposta"
                    )
                
                # Retornar no formato esperado pelo QuestaoFlow
                return {
                    "answer_output": answer_output,  # ← EXATO MESMO FORMATO
                    "messages": state["messages"] + [response],
                    "current_step": "answer_completed",
                    "step_count": state["step_count"] + 1
                }
                
            except Exception as e:
                # Log de erro e fallback
                return {
                    "answer_output": AnswerCrewOutput(
                        padrao_resposta=f"Erro na execução: {str(e)}"
                    ),
                    "messages": state["messages"],
                    "current_step": "answer_error",
                    "step_count": state["step_count"] + 1
                }
            
        return answer_agent_node
    
    def _limpar_json(self, raw_json: str) -> str:
        """
        Limpa o JSON retornado pela LLM (IGUAL ao método original).
        
        CRÍTICO: Este método deve ser IDÊNTICO ao usado em questao_flow.py
        """
        # Remover markdown code blocks
        json_str = re.sub(r'```json\s*|\s*```', '', raw_json)
        
        # Remover linhas em branco no início e fim
        json_str = json_str.strip()
        
        # Remover caracteres invisíveis
        json_str = json_str.replace('\u200b', '')
        
        # Remover BOM se presente
        if json_str.startswith('\ufeff'):
            json_str = json_str[1:]
        
        return json_str
```

#### **3.2.5 `src/subjective_question_generation/langgraph_agents/agent_factory.py`**
```python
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
```

### **3.3 ARQUIVOS A SEREM REMOVIDOS**

Após implementar os agentes LangGraph, estes arquivos devem ser REMOVIDOS:

```bash
# Remover pasta crews completa
rm -rf src/subjective_question_generation/crews/

# Arquivos específicos que serão removidos:
# - src/subjective_question_generation/crews/question_crew/question_crew.py
# - src/subjective_question_generation/crews/question_crew/config/agents.yaml
# - src/subjective_question_generation/crews/question_crew/config/tasks.yaml
# - src/subjective_question_generation/crews/answer_crew/answer_crew.py
# - src/subjective_question_generation/crews/answer_crew/config/agents.yaml
# - src/subjective_question_generation/crews/answer_crew/config/tasks.yaml
# - src/subjective_question_generation/crews/__init__.py
```

---

## 🔄 **FASE 4: INTEGRAÇÃO COM CREWAI FLOWS**

### **4.1 OBJETIVO**
Modificar `QuestaoFlow` para usar agentes LangGraph internamente, mas manter EXATAMENTE a mesma interface external (`@start()`, `@listen()`, `Flow.kickoff()`).

### **4.2 ARQUIVO PRINCIPAL A MODIFICAR**

#### **`src/subjective_question_generation/flow/questao_flow.py`**

**IMPORTS A MODIFICAR (linhas 17-21):**
```python
# REMOVER:
from ..crews.question_crew.question_crew import QuestionCrew
from ..crews.answer_crew.answer_crew import AnswerCrew

# ADICIONAR:
from ..langgraph_agents.agent_factory import LangGraphAgentFactory
from ..langgraph_agents.state_models import LangGraphState
from ..logging.json_logger import JSONFlowLogger
```

**MODIFICAR CLASSE `QuestaoFlow` (linha 47):**
```python
class QuestaoFlow(Flow):  # ← MANTIDA INTERFACE CREWAI FLOWS
    """
    Flow principal MANTENDO interface CrewAI Flows,
    mas usando LangGraph agents internamente.
    
    CRÍTICO: A interface externa deve permanecer IDÊNTICA,
    apenas a implementação interna muda para LangGraph.
    """
    
    def __init__(self, logger: Optional[FlowLogger] = None):
        super().__init__()
        # Manter logger legado para compatibilidade
        self.logger = logger or FlowLogger()
        # Adicionar novo logger JSON
        self.json_logger = JSONFlowLogger("questao_flow")
        
        self.start_time = None
        self.prompts_selecionados = {}
        
        # NOVO: Workflow LangGraph (substitui crews)
        self.langgraph_workflow = LangGraphAgentFactory.create_question_generation_workflow()
```

**MODIFICAR MÉTODO `executar_question_crew` (linha 119):**
```python
@listen(inicializar_fluxo)  # ← MANTIDA INTERFACE CREWAI
def executar_question_crew(self, inputs: dict) -> dict:
    """
    ANTES: Executava QuestionCrew.crew().kickoff()
    DEPOIS: Executa LangGraph workflow, mas mantém mesmo output.
    """
    
    self.json_logger.log_step("question_crew_start", "Iniciando Question Agent via LangGraph")
    
    try:
        # CONVERSÃO: inputs → LangGraphState
        langgraph_state = LangGraphAgentFactory.create_initial_state(
            disciplina=inputs.get('disciplina', 'Direito Civil'),
            tipo_questao=inputs.get('tipo_questao', 'padrao'),
            tipo_peca=inputs.get('tipo_peca'),
            numero_perguntas=inputs.get('numero_perguntas', 2),
            environment=inputs.get('environment', 'prod'),
            prompts_selecionados=self.prompts_selecionados,
            execution_id=self.json_logger.execution_id
        )
        
        # EXECUÇÃO: LangGraph ao invés de CrewAI
        # NOTA: Executar apenas até question_agent (não o workflow completo)
        question_result = self.langgraph_workflow.invoke(
            langgraph_state,
            config={"recursion_limit": 10}
        )
        
        # CONVERSÃO: LangGraphState → formato original
        question_output = question_result.get("question_output")
        
        if not question_output:
            raise ValueError("Question Agent não retornou output válido")
        
        self.json_logger.log_step("question_crew_complete", "Question Agent concluído", {
            "output_type": type(question_output).__name__,
            "disciplina": question_output.disciplina,
            "perguntas_count": len(question_output.perguntas)
        })
        
        # RETORNO: EXATO MESMO FORMATO que antes
        return {
            "inputs": inputs,
            "question_output": question_output  # ← QuestionCrewOutput MANTIDO
        }
        
    except Exception as e:
        self.json_logger.log_step("question_crew_error", f"Erro na Question Agent: {str(e)}", level="ERROR")
        raise
```

**MODIFICAR MÉTODO `executar_answer_crew` (linha 152):**
```python
@listen(executar_question_crew)  # ← MANTIDA INTERFACE CREWAI
def executar_answer_crew(self, flow_data: dict):
    """
    ANTES: Executava AnswerCrew.crew().kickoff()
    DEPOIS: Executa Answer Agent via LangGraph, mantém mesmo output.
    """
    
    try:
        self.json_logger.log_step("answer_crew_start", "Iniciando Answer Agent via LangGraph")
        
        # Extrair dados do flow (IGUAL ao antes)
        inputs = flow_data["inputs"]
        question_output = flow_data["question_output"]
        
        # CONVERSÃO: Criar estado para Answer Agent
        langgraph_state = LangGraphAgentFactory.create_initial_state(
            disciplina=inputs.get('disciplina', 'Direito Civil'),
            tipo_questao=inputs.get('tipo_questao', 'padrao'),
            tipo_peca=inputs.get('tipo_peca'),
            numero_perguntas=inputs.get('numero_perguntas', 2),
            environment=inputs.get('environment', 'prod'),
            prompts_selecionados=self.prompts_selecionados,
            execution_id=self.json_logger.execution_id
        )
        
        # Adicionar question_output ao estado
        langgraph_state["question_output"] = question_output
        langgraph_state["current_step"] = "ready_for_answer"
        
        # EXECUÇÃO: Answer Agent
        answer_agent = AnswerAgent()
        answer_node = answer_agent.create_agent_node()
        answer_result = answer_node(langgraph_state)
        
        # CONVERSÃO: Extrair answer_output
        answer_output = answer_result.get("answer_output")
        
        if not answer_output:
            raise ValueError("Answer Agent não retornou output válido")
        
        self.json_logger.log_step("answer_crew_complete", "Answer Agent concluído", {
            "output_type": type(answer_output).__name__,
            "padrao_resposta_length": len(answer_output.padrao_resposta)
        })
        
        # RETORNO: EXATO MESMO FORMATO que antes
        return {
            "inputs": inputs,
            "question_output": question_output,
            "answer_output": answer_output  # ← AnswerCrewOutput MANTIDO
        }
        
    except Exception as e:
        self.json_logger.log_step("answer_crew_error", f"Erro na Answer Agent: {str(e)}", level="ERROR")
        raise
```

### **4.3 OUTROS MÉTODOS MANTIDOS**

Os métodos `gerar_quesitos_variaveis` e `formatar_questao_final` devem ser MANTIDOS exatamente iguais, apenas com logging aprimorado:

```python
@listen(executar_answer_crew)
def gerar_quesitos_variaveis(self, flow_data: dict):
    """MANTIDO IGUAL - apenas melhorar logging."""
    
    self.json_logger.log_step("quesitos_start", "Iniciando geração de quesitos variáveis")
    
    # ... código atual MANTIDO IGUAL ...
    
    self.json_logger.log_step("quesitos_complete", f"Quesitos variáveis gerados", {
        "count": len(quesitos_variaveis),
        "tipo_questao": tipo_questao.value
    })

@listen(gerar_quesitos_variaveis)
def formatar_questao_final(self, flow_data: dict):
    """MANTIDO IGUAL - apenas melhorar logging."""
    
    self.json_logger.log_step("format_start", "Iniciando formatação final")
    
    # ... código atual MANTIDO IGUAL ...
    
    self.json_logger.log_step("format_complete", "Questão formatada com sucesso", {
        "tempo_total": tempo_geracao,
        "questao_id": questao_final.id_questao if hasattr(questao_final, 'id_questao') else 'N/A'
    })
```

---

## 🚀 **FASE 5: UNIFICAÇÃO COM FUNÇÃO `run_flow`**

### **5.1 OBJETIVO**
Criar UMA função `run_flow` que seja o ÚNICO ponto de entrada para execução de fluxos. Todos os arquivos (`api.py`, `main.py`, `run.py`) devem usar APENAS esta função.

### **5.2 ARQUIVO A CRIAR**

#### **`src/subjective_question_generation/flow_executor.py`**
```python
"""
Ponto único de execução para todos os fluxos.
Esta é a ÚNICA função que deve ser usada para executar workflows.

CRÍTICO: Todos os arquivos (api.py, main.py, run.py) devem usar
APENAS a função run_flow() definida neste módulo.
"""

from typing import Union, Dict, Any
import time
import asyncio
from datetime import datetime

from .models.flow_models import FlowInput, FlowOutput
from .flow.flow_manager import FlowManager
from .logging.json_logger import JSONFlowLogger
from .models.base import TipoQuestao, TipoPeca

def run_flow(flow_input: Union[FlowInput, Dict[str, Any]]) -> FlowOutput:
    """
    FUNÇÃO ÚNICA para executar qualquer fluxo do sistema.
    
    TODOS os pontos de entrada (api.py, main.py, run.py) devem 
    usar APENAS esta função para execução de workflows.
    
    Args:
        flow_input: FlowInput ou dict com parâmetros de entrada
        
    Returns:
        FlowOutput: Resultado padronizado da execução
        
    Examples:
        >>> # Via FlowInput
        >>> flow_input = FlowInput(disciplina="Direito Civil", tipo_questao=TipoQuestao.PADRAO)
        >>> resultado = run_flow(flow_input)
        
        >>> # Via dict
        >>> payload = {"disciplina": "Direito Penal", "tipo_questao": "parecer"}
        >>> resultado = run_flow(payload)
    """
    
    # Inicializar logger exclusivo para run_flow
    logger = JSONFlowLogger("run_flow")
    
    try:
        logger.log_step("flow_start", "🚀 Iniciando execução via run_flow", {
            "input_type": type(flow_input).__name__,
            "input_data": flow_input if isinstance(flow_input, dict) else flow_input.model_dump(),
            "timestamp": datetime.now().isoformat()
        })
        
        # PADRONIZAÇÃO DE ENTRADA
        if isinstance(flow_input, dict):
            # Validar e converter dict para FlowInput
            flow_input_obj = _dict_to_flow_input(flow_input)
            logger.log_step("input_conversion", "Dict convertido para FlowInput", {
                "original_keys": list(flow_input.keys()),
                "disciplina": flow_input_obj.disciplina,
                "tipo_questao": flow_input_obj.tipo_questao.value
            })
        elif isinstance(flow_input, FlowInput):
            flow_input_obj = flow_input
            logger.log_step("input_validation", "FlowInput validado", {
                "disciplina": flow_input_obj.disciplina,
                "tipo_questao": flow_input_obj.tipo_questao.value
            })
        else:
            raise ValueError(f"Tipo de entrada inválido: {type(flow_input)}. Esperado FlowInput ou dict.")
        
        # EXECUÇÃO VIA FLOW MANAGER
        logger.log_step("flow_manager_start", "Iniciando execução via FlowManager")
        
        flow_manager = FlowManager(logger=logger.get_legacy_logger())
        resultado = flow_manager.executar_fluxo(flow_input_obj)
        
        # VALIDAÇÃO DO RESULTADO
        if not isinstance(resultado, FlowOutput):
            raise ValueError(f"FlowManager retornou tipo inválido: {type(resultado)}. Esperado FlowOutput.")
        
        logger.log_step("flow_complete", "✅ Execução completa via run_flow", {
            "status": resultado.status,
            "tempo_execucao": resultado.tempo_execucao,
            "questao_gerada": resultado.questao_gerada is not None,
            "arquivo_salvo": resultado.arquivo_salvo
        })
        
        return resultado
        
    except Exception as e:
        logger.log_step("flow_error", f"❌ Erro na execução via run_flow: {str(e)}", {
            "error_type": type(e).__name__,
            "error_message": str(e)
        }, level="ERROR")
        
        # Retornar FlowOutput de erro padronizado
        return FlowOutput(
            questao_gerada={"erro": str(e)},
            tempo_execucao=0.0,
            status="error",
            mensagem=f"Erro na execução: {str(e)}",
            arquivo_salvo=""
        )

def _dict_to_flow_input(data: Dict[str, Any]) -> FlowInput:
    """
    Converte dict para FlowInput com validação.
    
    Args:
        data: Dicionário com dados de entrada
        
    Returns:
        FlowInput validado
    """
    # Converter strings de enum para enums
    if 'tipo_questao' in data and isinstance(data['tipo_questao'], str):
        data['tipo_questao'] = TipoQuestao(data['tipo_questao'])
    
    if 'tipo_peca' in data and isinstance(data['tipo_peca'], str):
        data['tipo_peca'] = TipoPeca(data['tipo_peca'])
    
    # Criar FlowInput com validação Pydantic
    return FlowInput(**data)

# FUNÇÃO ASYNC PARA COMPATIBILIDADE
async def run_flow_async(flow_input: Union[FlowInput, Dict[str, Any]]) -> FlowOutput:
    """
    Versão assíncrona da run_flow para compatibilidade com código async.
    
    Args:
        flow_input: FlowInput ou dict com parâmetros
        
    Returns:
        FlowOutput: Resultado da execução
    """
    # Executar run_flow em thread separada para não bloquear event loop
    loop = asyncio.get_event_loop()
    resultado = await loop.run_in_executor(None, run_flow, flow_input)
    return resultado
```

### **5.3 MODIFICAÇÕES NOS ARQUIVOS PRINCIPAIS**

#### **5.3.1 `src/subjective_question_generation/api.py`**

**IMPORT A ADICIONAR (após linha 21):**
```python
from .flow_executor import run_flow, run_flow_async
```

**MODIFICAR FUNÇÃO `gerar_questao` (linha 118):**
```python
@app.post("/gerar-questao", response_model=RespostaAPI)
async def gerar_questao(payload: PayloadEntrada):
    # ... código inicial mantido igual ...
    
    try:
        # ... validação mantida igual ...
        
        # MODIFICAÇÃO PRINCIPAL:
        # ANTES:
        # resultado = await executar_fluxo_por_payload(payload_dict)
        
        # DEPOIS:
        resultado = await run_flow_async(payload_dict)
        
        # ... resto do código mantido igual ...
```

**MODIFICAR FUNÇÃO `executar_tarefa_background` (linha 230):**
```python
async def executar_tarefa_background(task_id: str, payload: PayloadEntrada):
    try:
        # ... código inicial mantido igual ...
        
        # MODIFICAÇÃO:
        # ANTES:
        # resultado = await executar_fluxo_por_payload(payload_dict)
        
        # DEPOIS:
        resultado = await run_flow_async(payload_dict)
        
        # ... resto mantido igual ...
```

**MODIFICAR FUNÇÃO `testar_correspondencia_run_api` (linha 350):**
```python
@app.get("/teste-correspondencia")
async def testar_correspondencia_run_api():
    try:
        # ... código inicial mantido igual ...
        
        # MODIFICAÇÃO:
        # ANTES:
        # resultado = await executar_fluxo_por_payload(payload_teste)
        
        # DEPOIS:
        resultado = await run_flow_async(payload_teste)
        
        # ... resto mantido igual ...
```

#### **5.3.2 `src/subjective_question_generation/main.py`**

**IMPORT A ADICIONAR (após linha 12):**
```python
from .flow_executor import run_flow
```

**MODIFICAR FUNÇÃO `executar_fluxo_principal` (linha 26):**
```python
async def executar_fluxo_principal(flow_input: FlowInput) -> FlowOutput:
    # ... logs iniciais mantidos iguais ...
    
    try:
        # MODIFICAÇÃO PRINCIPAL:
        # ANTES:
        # flow_manager = FlowManager()
        # payload = {...}
        # resultado = await flow_manager.executar_fluxo(payload)
        
        # DEPOIS:
        resultado = run_flow(flow_input)
        
        # ... logs finais mantidos iguais ...
        return resultado
```

**MODIFICAR FUNÇÃO `executar_fluxo_por_payload` (linha 76):**
```python
async def executar_fluxo_por_payload(payload: Dict[str, Any]) -> FlowOutput:
    logger.info("🔗 EXECUTANDO FLUXO POR PAYLOAD")
    
    try:
        # MODIFICAÇÃO:
        # ANTES:
        # flow_manager = FlowManager()
        # return await flow_manager.executar_fluxo(payload)
        
        # DEPOIS:
        return run_flow(payload)
        
    except Exception as e:
        # ... tratamento de erro mantido igual ...
```

#### **5.3.3 `src/subjective_question_generation/run.py`**

**IMPORT A ADICIONAR (após linha 16):**
```python
from .flow_executor import run_flow
```

**MODIFICAR FUNÇÃO `main` (linha 18):**
```python
def main():
    """Função principal simplificada."""
    print("🚀 Sistema de Geração de Questões Jurídicas")
    
    # ... criação do flow_input mantida igual ...
    
    # MODIFICAÇÃO PRINCIPAL:
    # ANTES:
    # flow_manager = FlowManager()
    # resultado = flow_manager.executar_fluxo(flow_input)
    
    # DEPOIS:
    resultado = run_flow(flow_input)
    
    # ... exibição de resultado mantida igual ...
    return resultado
```

---

## 📦 **FASE 6: ATUALIZAÇÃO DE DEPENDÊNCIAS E DOCKERFILE**

### **6.1 ATUALIZAÇÃO DO `requirements.txt`**

**Adicionar ao arquivo existente:**
```txt
# ===== DEPENDÊNCIAS LANGGRAPH (NOVAS) =====
langgraph>=0.2.50
langchain>=0.3.0
langchain-core>=0.3.0  
langchain-openai>=0.2.0
langchain-community>=0.3.0

# ===== MANTER CREWAI FLOWS (SEM CREWS) =====
# Manter apenas funcionalidade de Flows, não Crews
crewai[tools]>=0.78.0

# ===== DEPENDÊNCIAS EXISTENTES MANTIDAS =====
pydantic>=2.0.0
fastapi>=0.100.0
uvicorn>=0.20.0
python-multipart>=0.0.6
aiofiles>=23.0.0

# ===== OUTRAS DEPENDÊNCIAS ATUAIS =====
# (manter todas as dependências que já existem no requirements.txt atual)
```

### **6.2 NOVO `Dockerfile`**

**Arquivo:** `Dockerfile` (raiz do projeto)
```dockerfile
# 1. Imagem base
FROM python:3.11-slim

# 2. Definir diretório de trabalho
WORKDIR /app

# 3. Instalar dependências do sistema (se necessário)
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 4. Copiar requirements primeiro (otimização de cache)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copiar código fonte (NOVA ESTRUTURA - src diretamente na raiz)
COPY src/ /app/

# 6. Criar pasta de logs persistente
RUN mkdir -p /app/debug_logs
RUN chmod 777 /app/debug_logs

# 7. Copiar pyproject.toml se existir
COPY pyproject.toml* ./

# 8. Instalar pacote em modo desenvolvimento
RUN pip install -e .

# 9. Variáveis de ambiente
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# 10. Expor porta
EXPOSE 8080

# 11. Volume para logs (opcional)
VOLUME ["/app/debug_logs"]

# 12. Comando de inicialização (USANDO NOVA ESTRUTURA)
CMD ["python", "-m", "uvicorn", "subjective_question_generation.api:app", "--host", "0.0.0.0", "--port", "8080"]
```

**MUDANÇAS PRINCIPAIS:**
- **Linha 5:** `COPY src/ /app/` (nova estrutura sem pasta duplicada)
- **Linha 6-7:** Criação da pasta `debug_logs` com permissões  
- **Linha 13:** CMD atualizado para estrutura correta

### **6.3 ATUALIZAÇÃO DO `pyproject.toml` (se existir)**

Se houver arquivo `pyproject.toml`, verificar se os paths estão corretos:

```toml
[build-system]
requires = ["setuptools>=45", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "subjective-question-generation"
version = "1.0.0"
description = "Sistema de geração de questões jurídicas com LangGraph"

[project.optional-dependencies]
dev = ["pytest", "black", "flake8"]

# VERIFICAR: Paths devem apontar para src/ na raiz
[tool.setuptools.packages.find] 
where = ["src"]
```

---

## 🧹 **FASE 7: LIMPEZA E REMOÇÃO DE CÓDIGO LEGADO**

### **7.1 ARQUIVOS/PASTAS A SEREM REMOVIDOS**

**COMANDOS DE LIMPEZA:**
```bash
# 1. Remover pasta crews completa (PRINCIPAL)
rm -rf src/subjective_question_generation/crews/

# 2. Remover pasta duplicada (se ainda existir)
rm -rf subjective_question_generation/subjective_question_generation/

# 3. Remover arquivos de cache Python
find . -name "__pycache__" -type d -exec rm -rf {} +
find . -name "*.pyc" -delete

# 4. Remover logs antigos (opcional)
rm -rf debug_logs/*.log

# 5. Verificar imports órfãos
grep -r "from.*crews" src/ || echo "Nenhum import órfão encontrado"
```

### **7.2 IMPORTS A SEREM ATUALIZADOS**

#### **7.2.1 `src/subjective_question_generation/__init__.py`**
```python
# REMOVER:
from .crews import QuestionCrew, AnswerCrew

# ADICIONAR:
from .langgraph_agents import QuestionAgent, AnswerAgent, LangGraphAgentFactory
from .flow_executor import run_flow, run_flow_async

# ATUALIZAR __all__:
__all__ = [
    # ... existing exports ...
    "QuestionAgent",
    "AnswerAgent", 
    "LangGraphAgentFactory",
    "run_flow",
    "run_flow_async"
]
```

#### **7.2.2 `src/subjective_question_generation/flow/__init__.py`**
```python
"""
Sistema de Flows para geração de questões jurídicas.

ATUALIZADO: Agora usa LangGraph agents internamente,
mas mantém interface CrewAI Flows.
"""

from .flow_manager import FlowManager
from .questao_flow import QuestaoFlow
from ..flow_executor import run_flow, run_flow_async  # ← NOVO

__all__ = [
    "FlowManager",
    "QuestaoFlow",
    "run_flow",         # ← NOVO
    "run_flow_async"    # ← NOVO
]
```

### **7.3 VERIFICAÇÕES DE LIMPEZA**

**Script de verificação:**
```bash
#!/bin/bash
# verify_cleanup.sh - Verificar limpeza completa

echo "🔍 Verificando limpeza..."

# 1. Verificar se crews foi removida
if [ -d "src/subjective_question_generation/crews" ]; then
    echo "❌ ERRO: Pasta crews ainda existe"
    exit 1
else
    echo "✅ Pasta crews removida"
fi

# 2. Verificar imports órfãos
if grep -r "from.*crews" src/ 2>/dev/null; then
    echo "❌ ERRO: Imports de crews encontrados"
    exit 1
else
    echo "✅ Nenhum import órfão de crews"
fi

# 3. Verificar se langgraph_agents existe
if [ -d "src/subjective_question_generation/langgraph_agents" ]; then
    echo "✅ Pasta langgraph_agents criada"
else
    echo "❌ ERRO: Pasta langgraph_agents não encontrada"
    exit 1
fi

# 4. Verificar flow_executor
if [ -f "src/subjective_question_generation/flow_executor.py" ]; then
    echo "✅ flow_executor.py criado"
else
    echo "❌ ERRO: flow_executor.py não encontrado"
    exit 1
fi

echo "✅ Limpeza verificada com sucesso!"
```

---

## ✅ **FASE 8: VALIDAÇÃO E TESTES**

### **8.1 PONTOS CRÍTICOS DE VALIDAÇÃO**

#### **8.1.1 MODELOS PYDANTIC (ZERO mudanças permitidas)**
- ✅ `QuestionCrewOutput` deve manter EXATA estrutura original
- ✅ `AnswerCrewOutput` deve manter EXATA estrutura original  
- ✅ `FlowInput` deve manter EXATA estrutura original
- ✅ `FlowOutput` deve manter EXATA estrutura original
- ✅ `TipoQuestao` e `TipoPeca` enums devem estar intocados

#### **8.1.2 SISTEMA question_config (ZERO mudanças permitidas)**
- ✅ `simple_prompt_selector.py` deve estar exatamente igual
- ✅ `prompt_selector.py` deve estar exatamente igual
- ✅ `quesitos_loader.py` deve estar exatamente igual
- ✅ Todos os arquivos YAML em `question_config/` intocados
- ✅ Estrutura `padrao/`, `parecer/`, `peca/` preservada

#### **8.1.3 Interface CrewAI Flows (ZERO mudanças na interface)**
- ✅ `@start()` decorator funcionando
- ✅ `@listen()` decorator funcionando  
- ✅ `Flow.kickoff()` método funcionando
- ✅ Assinaturas de método idênticas

### **8.2 SCRIPTS DE VALIDAÇÃO**

#### **8.2.1 `test_migration_validation.py`**
```python
"""
Script completo para validar migração CrewAI → LangGraph.
DEVE ser executado após cada fase para verificar integridade.
"""

import sys
import traceback
from pathlib import Path

# Adicionar src ao path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_imports():
    """Testa se todos os imports estão funcionando."""
    print("🔍 Testando imports...")
    
    try:
        from subjective_question_generation.flow_executor import run_flow
        from subjective_question_generation.models import FlowInput, FlowOutput
        from subjective_question_generation.models.base import TipoQuestao, TipoPeca
        from subjective_question_generation.langgraph_agents import QuestionAgent, AnswerAgent
        from subjective_question_generation.question_config.simple_prompt_selector import simple_prompt_selector
        print("✅ Todos os imports funcionando")
        return True
    except Exception as e:
        print(f"❌ Erro nos imports: {e}")
        traceback.print_exc()
        return False

def test_models_preservation():
    """Testa se modelos Pydantic foram preservados."""
    print("🔍 Testando preservação de modelos...")
    
    try:
        from subjective_question_generation.models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput
        from subjective_question_generation.models.base import TipoQuestao, TipoPeca
        
        # Testar criação de modelos
        tipo_questao = TipoQuestao.PADRAO
        tipo_peca = TipoPeca.CONTESTACAO
        
        question_output = QuestionCrewOutput(
            disciplina="Direito Civil",
            texto_apoio="Teste",
            tipo_texto_apoio="teste",
            perguntas=["Pergunta teste"],
            topicos_avaliacao=[]
        )
        
        answer_output = AnswerCrewOutput(
            padrao_resposta="Resposta teste"
        )
        
        print(f"✅ Modelos preservados: {type(question_output).__name__}, {type(answer_output).__name__}")
        return True
    except Exception as e:
        print(f"❌ Erro na preservação de modelos: {e}")
        traceback.print_exc()
        return False

def test_question_config_preservation():
    """Testa se sistema question_config foi preservado."""
    print("🔍 Testando preservação do question_config...")
    
    try:
        from subjective_question_generation.question_config.simple_prompt_selector import simple_prompt_selector
        from subjective_question_generation.models.base import TipoQuestao, TipoPeca
        
        # Testar seleção de prompts
        prompts = simple_prompt_selector.obter_prompts_para_crews(
            tipo_questao=TipoQuestao.PADRAO,
            tipo_peca=None
        )
        
        assert 'question_crew_prompt' in prompts
        assert 'answer_crew_prompt' in prompts
        
        print("✅ Sistema question_config preservado")
        return True
    except Exception as e:
        print(f"❌ Erro na preservação do question_config: {e}")
        traceback.print_exc()
        return False

def test_run_flow_function():
    """Testa função run_flow com execução real."""
    print("🔍 Testando função run_flow...")
    
    try:
        from subjective_question_generation.flow_executor import run_flow
        from subjective_question_generation.models import FlowInput
        from subjective_question_generation.models.base import TipoQuestao
        
        # Input de teste
        flow_input = FlowInput(
            disciplina="Direito Constitucional",
            tipo_questao=TipoQuestao.PADRAO,
            numero_perguntas=1
        )
        
        print("   Executando run_flow com input de teste...")
        resultado = run_flow(flow_input)
        
        # Validações
        assert hasattr(resultado, 'status'), "FlowOutput deve ter atributo 'status'"
        assert hasattr(resultado, 'questao_gerada'), "FlowOutput deve ter atributo 'questao_gerada'"
        assert hasattr(resultado, 'tempo_execucao'), "FlowOutput deve ter atributo 'tempo_execucao'"
        
        print(f"✅ run_flow funcionando - Status: {resultado.status}")
        return True
    except Exception as e:
        print(f"❌ Erro na função run_flow: {e}")
        traceback.print_exc()
        return False

def test_logging_system():
    """Testa sistema de logging JSON."""
    print("🔍 Testando sistema de logging...")
    
    try:
        from subjective_question_generation.logging.json_logger import JSONFlowLogger
        import os
        
        # Testar criação de logger
        logger = JSONFlowLogger("test_component")
        logger.log_step("test_step", "Mensagem de teste", {"key": "value"})
        
        # Verificar se arquivo foi criado
        log_files = list(Path("debug_logs").glob("*.json"))
        assert len(log_files) > 0, "Arquivo de log deve ser criado"
        
        print(f"✅ Sistema de logging funcionando - {len(log_files)} arquivos de log")
        return True
    except Exception as e:
        print(f"❌ Erro no sistema de logging: {e}")
        traceback.print_exc()
        return False

def main():
    """Executa todos os testes de validação."""
    print("🎯 INICIANDO VALIDAÇÃO COMPLETA DA MIGRAÇÃO")
    print("=" * 60)
    
    tests = [
        test_imports,
        test_models_preservation,
        test_question_config_preservation,
        test_logging_system,
        test_run_flow_function
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
            print("-" * 40)
        except Exception as e:
            print(f"❌ ERRO CRÍTICO no teste {test.__name__}: {e}")
            results.append(False)
            print("-" * 40)
    
    # Resumo final
    passed = sum(results)
    total = len(results)
    
    print("📊 RESULTADO FINAL:")
    print(f"   Testes aprovados: {passed}/{total}")
    
    if passed == total:
        print("🎉 MIGRAÇÃO VALIDADA COM SUCESSO!")
        return True
    else:
        print("❌ MIGRAÇÃO POSSUI PROBLEMAS - REVISAR")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
```

#### **8.2.2 `test_api_endpoints.py`**
```python
"""
Script para testar endpoints da API após migração.
"""

import requests
import json
import time

def test_api_endpoints():
    """Testa endpoints principais da API."""
    
    base_url = "http://localhost:8080"
    
    # 1. Testar health check
    print("🔍 Testando health check...")
    response = requests.get(f"{base_url}/health")
    assert response.status_code == 200
    print("✅ Health check OK")
    
    # 2. Testar geração de questão
    print("🔍 Testando geração de questão...")
    payload = {
        "disciplina": "Direito Civil",
        "tipo_questao": "padrao",
        "numero_perguntas": 2
    }
    
    response = requests.post(f"{base_url}/gerar-questao", json=payload)
    assert response.status_code == 200
    
    result = response.json()
    assert result["status"] == "success"
    assert result["questao"] is not None
    
    print("✅ Geração de questão OK")
    
    # 3. Testar correspondência
    print("🔍 Testando correspondência run.py vs API...")
    response = requests.get(f"{base_url}/teste-correspondencia")
    assert response.status_code == 200
    
    result = response.json()
    assert result["correspondencia"] == "OK"
    
    print("✅ Correspondência OK")

if __name__ == "__main__":
    test_api_endpoints()
    print("🎉 Todos os testes de API passaram!")
```

---

## 📋 **CHECKLIST DE PROGRESSO**

### **✅ FASE 1: REESTRUTURAÇÃO DO REPOSITÓRIO**
- [x] 1.1 Mover `src/` para raiz do projeto
- [x] 1.2 Remover pasta duplicada `subjective_question_generation/subjective_question_generation/`
- [x] 1.3 Criar pasta `debug_logs/` na raiz
- [x] 1.4 Criar estrutura `langgraph_agents/` e subpastas
- [x] 1.5 Verificar e corrigir imports afetados

### **✅ FASE 2: SISTEMA DE LOGGING APRIMORADO**
- [x] 2.1 Criar `logging/json_logger.py`
- [x] 2.2 Criar `logging/log_manager.py`  
- [x] 2.3 Atualizar `logging/__init__.py`
- [x] 2.4 Modificar logs em `questao_flow.py` (linhas específicas)
- [x] 2.5 Testar criação de arquivos JSON em `debug_logs/`

### **✅ FASE 3: MIGRAÇÃO CREWAI → LANGGRAPH**
- [x] 3.1 Criar `langgraph_agents/__init__.py`
- [x] 3.2 Criar `langgraph_agents/state_models.py`
- [x] 3.3 Criar `langgraph_agents/question_agent.py`
- [x] 3.4 Criar `langgraph_agents/answer_agent.py`
- [x] 3.5 Criar `langgraph_agents/agent_factory.py`
- [x] 3.6 Testar agentes independentemente

### **✅ FASE 4: INTEGRAÇÃO COM CREWAI FLOWS**
- [x] 4.1 Modificar imports em `questao_flow.py`
- [x] 4.2 Modificar `__init__` da classe `QuestaoFlow`
- [x] 4.3 Modificar método `executar_question_crew`
- [x] 4.4 Modificar método `executar_answer_crew`
- [x] 4.5 Aprimorar logging nos outros métodos
- [x] 4.6 Testar interface CrewAI Flows preservada

### **✅ FASE 5: UNIFICAÇÃO COM FUNÇÃO `run_flow`**
- [x] 5.1 Criar `flow_executor.py` com função `run_flow`
- [x] 5.2 Modificar `api.py` para usar `run_flow`
- [x] 5.3 Modificar `main.py` para usar `run_flow`
- [x] 5.4 Modificar `run.py` para usar `run_flow`
- [x] 5.5 Testar todos os pontos de entrada

### **✅ FASE 6: ATUALIZAÇÃO DE DEPENDÊNCIAS E DOCKERFILE**
- [x] 6.1 Atualizar `requirements.txt` com LangGraph
- [x] 6.2 Criar novo `Dockerfile` para estrutura correta
- [x] 6.3 Verificar `pyproject.toml` (se existir)
- [x] 6.4 Testar build do Docker
- [x] 6.5 Atualizar `docker-compose.yml` com volumes para logs

### **✅ FASE 7: LIMPEZA E REMOÇÃO DE CÓDIGO LEGADO**
- [x] 7.1 Remover pasta `crews/` completa
- [x] 7.2 Atualizar imports em `__init__.py` files
- [x] 7.3 Executar verificação de limpeza
- [x] 7.4 Verificar ausência de imports órfãos
- [x] 7.5 EXTRA: Limpeza de caches __pycache__

### **✅ FASE 8: VALIDAÇÃO E TESTES**
- [ ] 8.1 Executar `test_migration_validation.py`
- [ ] 8.2 Executar `test_api_endpoints.py`
- [ ] 8.3 Validar modelos Pydantic preservados
- [ ] 8.4 Validar sistema `question_config` intocado
- [ ] 8.5 Validar interface CrewAI Flows funcionando
- [ ] 8.6 Testar execução end-to-end

---

## 🚨 **PONTOS CRÍTICOS DE ATENÇÃO**

### **🔴 ALTA PRIORIDADE - NÃO PODE FALHAR:**
1. **Função `run_flow`** deve ser o ÚNICO ponto de entrada
2. **Modelos Pydantic** (`QuestionCrewOutput`, `AnswerCrewOutput`, `FlowInput`, `FlowOutput`) EXATAMENTE preservados
3. **Sistema `question_config`** deve permanecer 100% INTOCADO
4. **Interface CrewAI Flows** (`@start()`, `@listen()`, `Flow.kickoff()`) EXATAMENTE igual
5. **Logs JSON** com timestamp funcionando desde primeira execução

### **🟡 MÉDIA PRIORIDADE - IMPORTANTE:**
1. **Reestruturação de pastas** sem quebrar imports
2. **Dockerfile** funcionando com nova estrutura  
3. **Limpeza completa** de código legado
4. **Testes de validação** passando todos

### **🟢 BAIXA PRIORIDADE - MELHORIAS:**
1. **Performance** dos agentes LangGraph
2. **Logging adicional** além do JSON básico
3. **Documentação** da nova arquitetura

---

## 🎯 **ORDEM DE EXECUÇÃO RECOMENDADA**

1. **✅ VALIDAR PLANO:** Confirmar entendimento completo
2. **🔧 FASE 1:** Reestruturação (base para tudo)
3. **📝 FASE 2:** Logging (facilita debug das próximas fases)
4. **⚡ FASE 3:** Agentes LangGraph (núcleo da migração)
5. **🔄 FASE 4:** Integração Flows (manter interface)
6. **🚀 FASE 5:** Função `run_flow` (unificação)
7. **📦 FASE 6:** Dockerfile (ambiente)
8. **🧹 FASE 7:** Limpeza (remover legado)  
9. **✅ FASE 8:** Validação final

---

## 📚 **CONTEXTO TÉCNICO ADICIONAL**

### **ARQUIVOS PRESERVADOS INTOCADOS:**
```
src/subjective_question_generation/
├── models/                    ← 100% PRESERVADO
│   ├── base.py               ← TipoQuestao, TipoPeca, etc.
│   ├── crew_outputs.py       ← QuestionCrewOutput, AnswerCrewOutput
│   ├── flow_models.py        ← FlowInput, FlowOutput
│   ├── final_output.py       ← QuestaoJuridica
│   └── __init__.py           ← Exports
├── question_config/          ← 100% PRESERVADO
│   ├── simple_prompt_selector.py
│   ├── prompt_selector.py
│   ├── quesitos_loader.py
│   ├── padrao/
│   ├── parecer/
│   └── peca/
├── utils/                    ← 100% PRESERVADO
│   ├── formatador_deterministico.py
│   ├── quesitos_generator.py
│   ├── llms.py
│   └── [todos os outros]
└── tools/                    ← 100% PRESERVADO
    ├── web_search_tool.py
    └── [todos os outros]
```

### **ARQUIVOS MODIFICADOS COM CUIDADO:**
```
src/subjective_question_generation/
├── api.py                    ← Apenas linhas específicas (118, 230, 350)
├── main.py                   ← Apenas linhas específicas (26, 76)
├── run.py                    ← Apenas linha específica (38)
├── flow/
│   ├── questao_flow.py       ← Métodos específicos mantendo interface
│   └── flow_manager.py       ← Integração com logging
└── logging/
    ├── flow_logger.py        ← Manter + aprimorar
    └── __init__.py           ← Adicionar exports
```

### **ARQUIVOS COMPLETAMENTE NOVOS:**
```
src/subjective_question_generation/
├── flow_executor.py          ← FUNÇÃO run_flow ÚNICA
├── langgraph_agents/         ← SUBSTITUI crews/
│   ├── __init__.py
│   ├── state_models.py
│   ├── question_agent.py
│   ├── answer_agent.py
│   └── agent_factory.py
└── logging/
    ├── json_logger.py        ← LOGGING JSON ESTRUTURADO
    └── log_manager.py        ← GERENCIADOR CENTRALIZADO
```

---

**ESTE ARQUIVO TASKS.md CONTÉM TODO O CONTEXTO NECESSÁRIO PARA IMPLEMENTAR A MIGRAÇÃO COMPLETA. CADA FASE ESTÁ DETALHADA COM CÓDIGO ESPECÍFICO, ARQUIVOS AFETADOS, E PONTOS DE VALIDAÇÃO.**

**IMPORTANTE:** Manter este arquivo atualizado conforme progresso, marcando itens concluídos e adicionando observações específicas encontradas durante implementação. 