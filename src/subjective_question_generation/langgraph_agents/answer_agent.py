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
import time

# Imports preservados exatos
from ..models.crew_outputs import AnswerCrewOutput  # ← MANTIDO EXATO
from ..utils.llms import gpt4o_mini  # ← MANTIDO EXATO
from ..tools import WebSearchTool  # ← MANTIDO EXATO
from .state_models import LangGraphState
from ..logging.enhanced_flow_logger import EnhancedFlowLogger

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
            # Initialize enhanced logger
            logger = EnhancedFlowLogger("answer_agent")
            
            try:
                # Usar question_output EXATO do estado
                question_output = state["question_output"]  # ← QuestionCrewOutput
                
                if not question_output:
                    raise ValueError("question_output não encontrado no estado")
                
                # Log agent start with enhanced details
                agent_input = {
                    "question_output_available": question_output is not None,
                    "disciplina": state['disciplina'],
                    "tipo_questao": state['tipo_questao'].value,
                    "previous_step": state.get('current_step')
                }
                
                state_preview = {
                    "current_step": state.get('current_step'),
                    "step_count": state.get('step_count'),
                    "execution_id": state.get('execution_id'),
                    "question_generated": bool(question_output),
                    "messages_count": len(state.get('messages', []))
                }
                
                # Include preview of question output
                if question_output:
                    question_preview = {
                        "disciplina": question_output.disciplina,
                        "perguntas_count": len(question_output.perguntas),
                        "texto_apoio_length": len(question_output.texto_apoio),
                        "tipo_texto_apoio": question_output.tipo_texto_apoio
                    }
                    state_preview.update(question_preview)
                
                logger.log_agent_start("AnswerAgent", agent_input, state_preview)
                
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
                
                # Log LLM interaction start
                prompt_preview = f"System: {prompt_dinamico[:200]}...\nHuman: Question data + instructions..."
                
                # Executar LLM com tools (igual à crew)
                llm_start_time = time.time()
                llm_with_tools = self.llm.bind_tools(self.tools)
                response = llm_with_tools.invoke(messages)
                llm_execution_time = time.time() - llm_start_time
                
                # Log LLM interaction with response preview
                response_preview = response.content[:500] if hasattr(response, 'content') else str(response)[:500]
                logger.log_llm_interaction("AnswerAgent", prompt_preview, response_preview, llm_execution_time)
                
                # Processar resposta igual à crew
                raw_content = response.content
                
                # Limpar JSON igual ao método da crew
                json_limpo = self._limpar_json(raw_content)
                
                # Parse para AnswerCrewOutput (MANTIDO EXATO)
                try:
                    parsed_data = json.loads(json_limpo)
                    answer_output = AnswerCrewOutput(**parsed_data)
                    
                    # Log successful parsing
                    logger.log_step("json_parsing", "✅ Answer JSON parsed successfully", {
                        "parsed_fields": list(parsed_data.keys()),
                        "padrao_resposta_length": len(parsed_data.get('padrao_resposta', ''))
                    })
                    
                except (json.JSONDecodeError, ValidationError) as e:
                    # Log parsing error
                    logger.log_step("json_parsing_error", f"❌ Answer JSON parsing failed: {str(e)}", {
                        "raw_content_preview": raw_content[:200],
                        "cleaned_json_preview": json_limpo[:200],
                        "error_type": type(e).__name__
                    }, level="ERROR")
                    
                    # Fallback igual à crew original
                    answer_output = AnswerCrewOutput(
                        padrao_resposta="Erro na geração do padrão de resposta"
                    )
                
                # Log agent completion
                output_data = {
                    "answer_output": answer_output.model_dump(),
                    "current_step": "answer_completed",
                    "step_count": state["step_count"] + 1
                }
                
                logger.log_agent_completion("AnswerAgent", output_data, success=True)
                
                # Retornar no formato esperado pelo QuestaoFlow
                return {
                    "answer_output": answer_output,  # ← EXATO MESMO FORMATO
                    "messages": state["messages"] + [response],
                    "current_step": "answer_completed",
                    "step_count": state["step_count"] + 1
                }
                
            except Exception as e:
                # Log error with enhanced logging
                error_output = {
                    "answer_output": AnswerCrewOutput(
                        padrao_resposta=f"Erro na execução: {str(e)}"
                    ).model_dump(),
                    "current_step": "answer_error",
                    "step_count": state.get("step_count", 0) + 1
                }
                
                # Try to log completion with error if logger exists
                try:
                    logger.log_agent_completion("AnswerAgent", error_output, success=False, error=str(e))
                except:
                    # If logger fails, continue without logging
                    pass
                
                # Log de erro e fallback
                return {
                    "answer_output": AnswerCrewOutput(
                        padrao_resposta=f"Erro na execução: {str(e)}"
                    ),
                    "messages": state.get("messages", []),
                    "current_step": "answer_error",
                    "step_count": state.get("step_count", 0) + 1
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