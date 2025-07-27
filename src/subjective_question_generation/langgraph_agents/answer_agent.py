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