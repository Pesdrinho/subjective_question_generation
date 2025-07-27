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
import time

# Imports preservados exatos
from ..models.crew_outputs import QuestionCrewOutput  # ← MANTIDO EXATO
from ..question_config.simple_prompt_selector import simple_prompt_selector  # ← MANTIDO EXATO
from ..tools import WebSearchTool  # ← MANTIDO EXATO
from ..utils.llms import gemini_flash  # ← MANTIDO EXATO
from .state_models import LangGraphState
from ..logging.enhanced_flow_logger import EnhancedFlowLogger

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
            # Initialize enhanced logger
            logger = EnhancedFlowLogger("question_agent")
            
            try:
                # Log agent start with state preview
                agent_input = {
                    "disciplina": state['disciplina'],
                    "tipo_questao": state['tipo_questao'].value,
                    "tipo_peca": state['tipo_peca'].value if state['tipo_peca'] else None
                }
                
                state_preview = {
                    "current_step": state.get('current_step'),
                    "step_count": state.get('step_count'),
                    "execution_id": state.get('execution_id'),
                    "messages_count": len(state.get('messages', []))
                }
                
                logger.log_agent_start("QuestionAgent", agent_input, state_preview)
                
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
                
                # Log LLM interaction start
                prompt_preview = f"System: {prompt_dinamico[:200]}...\nHuman: {human_message.content[:300]}..."
                
                # Executar LLM com tools (igual à crew)
                llm_start_time = time.time()
                llm_with_tools = self.llm.bind_tools(self.tools)
                response = llm_with_tools.invoke(messages)
                llm_execution_time = time.time() - llm_start_time
                
                # Log LLM interaction with response preview
                response_preview = response.content[:500] if hasattr(response, 'content') else str(response)[:500]
                logger.log_llm_interaction("QuestionAgent", prompt_preview, response_preview, llm_execution_time)
                
                # Processar resposta igual à crew
                raw_content = response.content
                
                # Limpar JSON igual ao método da crew
                json_limpo = self._limpar_json(raw_content)
                
                # Parse para QuestionCrewOutput (MANTIDO EXATO)
                try:
                    parsed_data = json.loads(json_limpo)
                    question_output = QuestionCrewOutput(**parsed_data)
                    
                    # Log successful parsing
                    logger.log_step("json_parsing", "✅ JSON parsed successfully", {
                        "parsed_fields": list(parsed_data.keys()),
                        "perguntas_count": len(parsed_data.get('perguntas', [])),
                        "topicos_count": len(parsed_data.get('topicos_avaliacao', []))
                    })
                    
                except (json.JSONDecodeError, ValidationError) as e:
                    # Log parsing error
                    logger.log_step("json_parsing_error", f"❌ JSON parsing failed: {str(e)}", {
                        "raw_content_preview": raw_content[:200],
                        "cleaned_json_preview": json_limpo[:200],
                        "error_type": type(e).__name__
                    }, level="ERROR")
                    
                    # Fallback igual à crew original
                    question_output = QuestionCrewOutput(
                        disciplina=state['disciplina'],
                        texto_apoio="Erro na geração do texto de apoio",
                        tipo_texto_apoio="erro",
                        perguntas=["Pergunta não gerada devido a erro"],
                        topicos_avaliacao=[]
                    )
                
                # Log agent completion
                output_data = {
                    "question_output": question_output.model_dump(),
                    "current_step": "question_completed",
                    "step_count": state["step_count"] + 1
                }
                
                logger.log_agent_completion("QuestionAgent", output_data, success=True)
                
                # Retornar no formato esperado pelo QuestaoFlow
                return {
                    "question_output": question_output,  # ← EXATO MESMO FORMATO
                    "messages": state["messages"] + [response],
                    "current_step": "question_completed",
                    "step_count": state["step_count"] + 1
                }
                
            except Exception as e:
                # Log error with enhanced logging
                error_output = {
                    "question_output": QuestionCrewOutput(
                        disciplina=state.get('disciplina', 'Unknown'),
                        texto_apoio=f"Erro na execução: {str(e)}",
                        tipo_texto_apoio="erro",
                        perguntas=["Erro na geração"],
                        topicos_avaliacao=[]
                    ).model_dump(),
                    "current_step": "question_error",
                    "step_count": state.get("step_count", 0) + 1
                }
                
                # Try to log completion with error if logger exists
                try:
                    logger.log_agent_completion("QuestionAgent", error_output, success=False, error=str(e))
                except:
                    # If logger fails, continue without logging
                    pass
                
                # Log de erro e fallback
                return {
                    "question_output": QuestionCrewOutput(
                        disciplina=state.get('disciplina', 'Unknown'),
                        texto_apoio=f"Erro na execução: {str(e)}",
                        tipo_texto_apoio="erro",
                        perguntas=["Erro na geração"],
                        topicos_avaliacao=[]
                    ),
                    "messages": state.get("messages", []),
                    "current_step": "question_error",
                    "step_count": state.get("step_count", 0) + 1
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