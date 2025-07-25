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
from ..utils.constants import MATERIAS, MATERIAS_OPCOES
from ..crews.question_crew.question_crew import QuestionCrew
from ..crews.answer_crew.answer_crew import AnswerCrew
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
    Flow principal para geração de questões jurídicas seguindo documentação CrewAI.
    
    Usa FlowInput e FlowOutput como base conforme recomendado.
    Inclui seleção dinâmica de prompts baseada no tipo de questão.
    """
    
    def __init__(self, logger: Optional[FlowLogger] = None):
        super().__init__()
        self.logger = logger or FlowLogger()
        self.start_time = None
        self.prompts_selecionados = {}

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

    @listen(inicializar_fluxo)
    def executar_question_crew(self, inputs: dict) -> dict:
        """Executa a QuestionCrew para gerar o texto de apoio e as perguntas específicas."""
        self.logger.info("Iniciando execução da QuestionCrew")
        
        crew = QuestionCrew()
        result = crew.crew().kickoff()
        
        self.logger.info("QuestionCrew concluída. Processando resultado...")
        self.logger.debug(f"Output completo da QuestionCrew:\n{result.raw}")
        
        try:
            json_limpo = self._limpar_json(result.raw)
            self.logger.debug(f"JSON limpo da QuestionCrew:\n{json_limpo}")
            
            output = QuestionCrewOutput.model_validate_json(json_limpo)
            self.logger.info("Output da QuestionCrew validado com sucesso")
            
            # Retornar estrutura de dados para próxima etapa
            return {
                "inputs": inputs,
                "question_output": output
            }
            
        except ValidationError as e:
            self.logger.error(f"Erro de validação no output da QuestionCrew: {str(e)}")
            raise
        except Exception as e:
            self.logger.error(f"Erro ao processar output da QuestionCrew: {str(e)}")
            raise

    @listen(executar_question_crew)
    def executar_answer_crew(self, flow_data: dict):
        """
        Executa Answer Crew com prompts dinâmicos.
        """
        try:
            self.logger.info("🚀 Executando Answer Crew com prompts dinâmicos...")
            
            # Extrair dados do flow
            inputs = flow_data["inputs"]
            question_output = flow_data["question_output"]
            
            # Criar answer crew
            answer_crew = AnswerCrew()
            
            # Preparar inputs
            crew_inputs = {
                'disciplina': inputs.get('disciplina', 'Direito Civil'),
                'tipo_questao': inputs.get('tipo_questao', 'padrao'),
                'tipo_peca': inputs.get('tipo_peca'),
                'prompt_dinamico': self.prompts_selecionados.get('answer_crew_prompt', 'Prompt padrão para geração de resposta.'),
                'question_crew_output': _serializar_para_crew(question_output)
            }
            
            self.logger.info(f"📝 Usando prompt: {crew_inputs['prompt_dinamico'][:100]}...")
            
            # Executar crew
            self.logger.info("⚡ Iniciando execução da Answer Crew...")
            result = answer_crew.crew().kickoff(inputs=crew_inputs)
            self.logger.info(f"📊 Answer Crew retornou: tipo={type(result)}")
            
            # LOG DETALHADO DO RESULTADO BRUTO
            if hasattr(result, 'raw'):
                self.logger.info(f"📄 Result.raw (primeiras 200 chars): {str(result.raw)[:200]}...")
            
            # Validar resultado
            if not result:
                raise ValueError("Answer Crew não retornou resultado")
            
            # Extrair output
            if not hasattr(result, 'raw'):
                raise ValueError("Answer Crew não retornou raw output")
            
            # Converter raw para AnswerCrewOutput
            try:
                # Limpar JSON antes do parse
                json_str = self._limpar_json(result.raw)
                
                # Tentar fazer o parse
                raw_data = json.loads(json_str)
                answer_output = AnswerCrewOutput(**raw_data)
                self.logger.info("✅ Raw output convertido para AnswerCrewOutput")
            except Exception as e:
                self.logger.error(f"❌ Erro ao converter raw output: {e}")
                raise ValueError("Erro ao converter raw output para AnswerCrewOutput")
            
            # Retornar dados para próxima etapa
            return {
                "inputs": inputs,
                "question_output": question_output,
                "answer_output": answer_output
            }
            
        except Exception as e:
            self.logger.error(f"❌ Erro na execução da Answer Crew: {e}")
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
            
            # Retornar questão final
            return questao_final
            
        except Exception as e:
            self.logger.error(f"❌ Erro na formatação final da questão: {e}")
            raise