"""
Flow principal para geração de questões jurídicas seguindo documentação CrewAI.

Usa FlowInput e FlowOutput como base conforme recomendado.
Inclui seleção dinâmica de prompts baseada no tipo de questão.
"""

import json
from typing import Optional, Dict, Any, List
from datetime import datetime
import time
import re

from crewai.flow import Flow, listen, start

from ..logging import FlowLogger
from ..logging.json_logger import JSONFlowLogger
from ..utils.constants import MATERIAS, MATERIAS_OPCOES
from ..langgraph_agents.agent_factory import LangGraphAgentFactory
from ..langgraph_agents.state_models import LangGraphState
from ..langgraph_agents.answer_agent import AnswerAgent
from ..models.base import TipoQuestao, TipoPeca, QuesitosFixos, QuesitoCriterio
from ..models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput
from ..models.flow_models import FlowInput, FlowOutput
from ..question_config.simple_prompt_selector import simple_prompt_selector
from ..utils.quesitos_generator import quesitos_generator
from ..utils.formatador_deterministico import formatar_questao_juridica_deterministicamente
from pydantic import ValidationError

def _serializar_para_crew(obj):
    """Serializa objetos para tipos compatíveis com CrewAI."""
    if hasattr(obj, 'model_dump'):
        data = obj.model_dump()
    else:
        data = obj
    
    def converter_tipos(item):
        if isinstance(item, datetime):
            return item.isoformat()
        elif isinstance(item, dict):
            return {k: converter_tipos(v) for k, v in item.items()}
        elif isinstance(item, list):
            return [converter_tipos(v) for v in item]
        else:
            return item
    
    return converter_tipos(data)

class QuestaoFlow(Flow):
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

    def _limpar_json(self, raw_json: str) -> str:
        """
        Limpa o JSON retornado pela LLM para garantir que é válido.
        
        Args:
            raw_json: JSON bruto retornado pela LLM
            
        Returns:
            JSON limpo e válido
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
        
        self.logger.debug(f"🔧 JSON limpo: {json_str[:200]}...")
        return json_str

    @start()
    def inicializar_fluxo(self):
        """
        Ponto de entrada do fluxo.
        
        O Flow vai automaticamente fornecer os inputs via self.state.
        """
        self.start_time = time.time()
        
        # Obter inputs do state
        inputs = self.state
        
        self.logger.info(f"🚀 INICIANDO FLUXO COM PROMPTS DINÂMICOS")
        self.json_logger.log_step("initialize_flow", "🚀 INICIANDO FLUXO COM PROMPTS DINÂMICOS", {
            "disciplina": inputs.get('disciplina', 'N/A'),
            "tipo_questao": inputs.get('tipo_questao', 'N/A'),
            "tipo_peca": inputs.get('tipo_peca')
        })
        self.logger.info(f"📚 Disciplina: {inputs.get('disciplina', 'N/A')}")
        self.logger.info(f"📋 Tipo: {inputs.get('tipo_questao', 'N/A')}")
        tipo_peca = inputs.get('tipo_peca')
        if tipo_peca:
            self.logger.info(f"⚖️ Peça: {tipo_peca}")
        
        # SELECIONAR PROMPTS DINÂMICOS
        tipo_questao = TipoQuestao(inputs.get('tipo_questao', 'padrao'))
        tipo_peca_enum = TipoPeca(tipo_peca) if tipo_peca else None
        
        self.prompts_selecionados = simple_prompt_selector.obter_prompts_para_crews(
            tipo_questao=tipo_questao,
            tipo_peca=tipo_peca_enum
        )
        
        self.logger.info(f"✅ Prompts selecionados baseado no tipo: {tipo_questao.value}")
        if tipo_peca_enum:
            self.logger.info(f"📄 Peça específica: {tipo_peca_enum.value}")
        
        return inputs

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

    @listen(executar_answer_crew)
    def gerar_quesitos_variaveis(self, flow_data: dict):
        """
        Gera quesitos variáveis baseados no padrão de resposta.
        """
        try:
            inputs = flow_data["inputs"]
            question_output = flow_data["question_output"]
            answer_output = flow_data["answer_output"]
            
            self.logger.info("🎯 Iniciando geração de quesitos variáveis")
            self.json_logger.log_step("quesitos_start", "Iniciando geração de quesitos variáveis")
            
            # Converter strings para enums
            tipo_questao = TipoQuestao(inputs.get('tipo_questao', 'padrao'))
            tipo_peca = TipoPeca(inputs.get('tipo_peca')) if inputs.get('tipo_peca') else None
            
            self.logger.info(f"📋 Tipo: {tipo_questao.value}")
            if tipo_peca:
                self.logger.info(f"📄 Peça: {tipo_peca.value}")
            
            # Extrair padrão de resposta
            padrao_resposta = ""
            if answer_output and hasattr(answer_output, 'padrao_resposta'):
                padrao_resposta = answer_output.padrao_resposta
            elif answer_output and hasattr(answer_output, 'model_dump'):
                answer_dict = answer_output.model_dump()
                padrao_resposta = answer_dict.get('padrao_resposta', '')
            
            if not padrao_resposta:
                self.logger.warning("⚠️ Padrão de resposta vazio, usando fallback")
                # Usar quesitos de fallback
                quesitos_variaveis = quesitos_generator.gerar_quesitos_fallback(tipo_questao)
            else:
                self.logger.info(f"📝 Padrão de resposta: {len(padrao_resposta)} chars")
                
                # Gerar quesitos variáveis via LLM
                quesitos_variaveis = quesitos_generator.gerar_quesitos_variaveis(
                    padrao_resposta=padrao_resposta,
                    tipo_questao=tipo_questao,
                    tipo_peca=tipo_peca
                )
            
            self.logger.info(f"✅ {len(quesitos_variaveis)} quesitos variáveis gerados")
            
            self.json_logger.log_step("quesitos_complete", f"Quesitos variáveis gerados", {
                "count": len(quesitos_variaveis),
                "tipo_questao": tipo_questao.value
            })
            
            # Retornar dados completos para formatação
            return {
                "inputs": inputs,
                "question_output": question_output,
                "answer_output": answer_output,
                "quesitos_variaveis": quesitos_variaveis
            }
            
        except Exception as e:
            self.logger.error(f"❌ Erro na geração de quesitos variáveis: {e}")
            raise

    @listen(gerar_quesitos_variaveis)
    def formatar_questao_final(self, flow_data: dict):
        """
        Formatação final da questão com quesitos variáveis gerados.
        """
        try:
            inputs = flow_data["inputs"]
            question_output = flow_data["question_output"]
            answer_output = flow_data["answer_output"]
            quesitos_variaveis = flow_data["quesitos_variaveis"]
            
            self.logger.info("📋 FORMATANDO QUESTÃO FINAL")
            self.json_logger.log_step("format_start", "Iniciando formatação final")
            
            # Converter strings para enums
            tipo_questao = TipoQuestao(inputs.get('tipo_questao', 'padrao'))
            tipo_peca = TipoPeca(inputs.get('tipo_peca')) if inputs.get('tipo_peca') else None
            
            self.logger.info(f"🔧 Chamando formatador com:")
            self.logger.info(f"   - disciplina: {inputs.get('disciplina', 'Direito Civil')}")
            self.logger.info(f"   - tipo_questao: {tipo_questao}")
            self.logger.info(f"   - tipo_peca: {tipo_peca}")
            
            # Calcular tempo de geração
            tempo_geracao = time.time() - self.start_time
            self.logger.info(f"⏱️ Tempo de geração: {tempo_geracao:.2f}s")
            
            # Formatar questão
            questao_final = formatar_questao_juridica_deterministicamente(
                disciplina=inputs.get('disciplina', 'Direito Civil'),
                tipo_questao=tipo_questao,
                tipo_peca=tipo_peca,
                question_output=question_output,
                answer_output=answer_output,
                quesitos_variaveis=quesitos_variaveis,
                tempo_geracao=tempo_geracao
            )
            
            self.logger.info("✅ QUESTÃO FORMATADA COM SUCESSO")
            
            self.json_logger.log_step("format_complete", "Questão formatada com sucesso", {
                "tempo_total": tempo_geracao,
                "questao_id": questao_final.id_questao if hasattr(questao_final, 'id_questao') else 'N/A'
            })
            
            # Retornar questão final
            return questao_final
            
        except Exception as e:
            self.logger.error(f"❌ Erro na formatação final da questão: {e}")
            raise