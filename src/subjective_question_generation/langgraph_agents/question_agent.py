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