"""
Flow principal para geração de questões jurídicas.

Este módulo contém o fluxo de trabalho principal, limpo e modular,
responsável por coordenar as crews e gerenciar o estado.
"""

import json
from typing import Optional
from datetime import datetime

from crewai.flow import Flow, listen, start

from ..logging import FlowLogger
from ..constants import MATERIAS, MATERIAS_OPCOES
from ..crews.question_crew.question_crew import QuestionCrew
from ..crews.answer_crew.answer_crew import AnswerCrew

class QuestaoFlow(Flow):
    """
    Flow principal para geração de questões jurídicas.
    
    Coordena a execução sequencial das crews e mantém o estado
    consistente durante todo o processo.
    """
    
    def __init__(self, logger: Optional[FlowLogger] = None):
        super().__init__()
        self.logger = logger or FlowLogger()
        
    @start()
    def inicializar_fluxo(self):
        if hasattr(self.state, 'get'):
            disciplina = self.state.get("disciplina", "Direito Civil")
            id_materia = self.state.get("id_materia", "")
        else:
            disciplina = getattr(self.state, "disciplina", "Direito Civil")
            id_materia = getattr(self.state, "id_materia", "")
        
        try:
            disciplina_validada = self._validar_disciplina(disciplina)
            id_materia_validado = MATERIAS.get(disciplina_validada, id_materia)
            tipo_questao = self._get_state_value("tipo_questao", "padrao")
            tipo_peca = self._get_state_value("tipo_peca", None)
            
            if hasattr(self.state, 'get'):
                self.state["disciplina"] = disciplina_validada
                self.state["id_materia"] = id_materia_validado
                self.state["tipo_questao"] = tipo_questao
                self.state["tipo_peca"] = tipo_peca
                self.state["question_output"] = None
                self.state["answer_output"] = None
                self.state["formatter_output"] = None
            else:
                setattr(self.state, "disciplina", disciplina_validada)
                setattr(self.state, "id_materia", id_materia_validado)
                setattr(self.state, "tipo_questao", tipo_questao)
                setattr(self.state, "tipo_peca", tipo_peca)
                setattr(self.state, "question_output", None)
                setattr(self.state, "answer_output", None)
                setattr(self.state, "formatter_output", None)
            
            self.logger.info(f"Fluxo inicializado para disciplina: {disciplina_validada}")
            return disciplina_validada
            
        except Exception as e:
            error_msg = f"Erro na inicialização: {str(e)}"
            self.logger.error(error_msg)
            raise
    
    @listen(inicializar_fluxo)
    def gerar_questao_base(self, disciplina):
        disciplina_state = self._get_state_value("disciplina", disciplina)
        id_materia_state = self._get_state_value("id_materia", "")
        tipo_questao_state = self._get_state_value("tipo_questao", "padrao")
        tipo_peca_state = self._get_state_value("tipo_peca", None)
        
        try:
            question_crew = QuestionCrew()
            crew_inputs = {
                "disciplina": disciplina_state,
                "id_materia": id_materia_state,
                "tipo_questao": tipo_questao_state,
                "tipo_peca": tipo_peca_state
            }
            self.logger.info(f"Executando Question Crew com inputs: {crew_inputs}")
            result = question_crew.crew().kickoff(inputs=crew_inputs)
            question_output = self._processar_resultado_question_crew(result)
            self._set_state_value("question_output", question_output)
            self.logger.info("Question Crew executada com sucesso")
            return question_output
        except Exception as e:
            error_msg = f"Erro na Question Crew: {str(e)}"
            self.logger.error(error_msg)
            raise
    
    @listen(gerar_questao_base)
    def gerar_respostas(self, question_output):
        if not question_output:
            raise ValueError("Output da Question Crew não encontrado")
        
        try:
            answer_crew = AnswerCrew()
            if question_output and hasattr(question_output, 'model_dump'):
                question_data = question_output.model_dump(mode='json')
            else:
                question_data = {
                    "disciplina": "Direito Civil",
                    "texto_apoio": "Texto de apoio não disponível",
                    "perguntas": ["Pergunta não disponível"]
                }
            crew_inputs = {
                "question_data": question_data,
                "disciplina": self._get_state_value("disciplina", "Direito Civil"),
                "id_materia": self._get_state_value("id_materia", ""),
                "tipo_questao": self._get_state_value("tipo_questao", "padrao"),
                "tipo_peca": self._get_state_value("tipo_peca", None)
            }
            self.logger.info("Executando Answer Crew")
            result = answer_crew.crew().kickoff(inputs=crew_inputs)
            answer_output = self._processar_resultado_answer_crew(result)
            self._set_state_value("answer_output", answer_output)
            self.logger.info("Answer Crew executada com sucesso")
            return answer_output
        except Exception as e:
            error_msg = f"Erro na Answer Crew: {str(e)}"
            self.logger.error(error_msg)
            raise
    
    @listen(gerar_respostas)
    def formatar_questao_final_deterministicamente(self, answer_output):
        try:
            question_output = self._get_state_value("question_output", None)
            if not question_output:
                self.logger.warning("Question output não encontrado no estado")
                question_output = self._create_dummy_question_output()
            if not answer_output:
                self.logger.warning("Answer output não fornecido")
                answer_output = self._create_dummy_answer_output()
            from ..formatador_deterministico import formatar_questao_juridica_deterministicamente, validar_outputs_crews
            from ..models.base import TipoQuestao, TipoPeca
            valido, erro = validar_outputs_crews(question_output, answer_output)
            if not valido:
                self.logger.warning(f"Outputs inválidos: {erro}. Criando questão de fallback.")
                fallback_questao = self._create_questao_juridica_fallback()
                self._set_state_value("formatter_output", fallback_questao)
                return fallback_questao
            disciplina = self._get_state_value("disciplina", "Direito Civil")
            id_materia = self._get_state_value("id_materia", "")
            tipo_questao_raw = self._get_state_value("tipo_questao", "padrao")
            try:
                if hasattr(tipo_questao_raw, 'value'):
                    tipo_questao_enum = TipoQuestao(tipo_questao_raw.value)
                else:
                    tipo_questao_enum = TipoQuestao(str(tipo_questao_raw).lower())
            except ValueError:
                tipo_questao_enum = TipoQuestao.PADRAO
            tipo_peca_raw = self._get_state_value("tipo_peca", None)
            try:
                if tipo_peca_raw and hasattr(tipo_peca_raw, 'value'):
                    tipo_peca_enum = TipoPeca(tipo_peca_raw.value)
                elif tipo_peca_raw:
                    tipo_peca_enum = TipoPeca(str(tipo_peca_raw).lower())
                else:
                    tipo_peca_enum = None
            except (ValueError, TypeError):
                tipo_peca_enum = None
            self.logger.info(f"🔄 Formatando questão DETERMINISTICAMENTE (sem LLM)")
            self.logger.info(f"📚 Disciplina: {disciplina}")
            self.logger.info(f"📋 Tipo: {tipo_questao_enum.value}")
            if tipo_peca_enum:
                self.logger.info(f"⚖️ Peça: {tipo_peca_enum.value}")
            questao_formatada = formatar_questao_juridica_deterministicamente(
                disciplina=disciplina,
                tipo_questao=tipo_questao_enum,
                tipo_peca=tipo_peca_enum,
                question_output=question_output,
                answer_output=answer_output,
                id_materia=id_materia
            )
            self._set_state_value("formatter_output", questao_formatada)
            self._set_state_value("is_completed", True)
            self.logger.info("✅ QUESTÃO FORMATADA DETERMINISTICAMENTE - FLUXO COMPLETO")
            self.logger.info(f"🆔 ID da questão: {questao_formatada.id_questao}")
            return questao_formatada
        except Exception as e:
            error_msg = f"Erro na formatação determinística: {str(e)}"
            self.logger.error(error_msg)
            fallback_questao = self._create_questao_juridica_fallback()
            self._set_state_value("formatter_output", fallback_questao)
            self._set_state_value("is_completed", True)
            self.logger.warning("⚠️ Usando questão de fallback devido a erro")
            return fallback_questao
    
    def _get_state_value(self, key: str, default=None):
        if hasattr(self.state, 'get'):
            return self.state.get(key, default)
        else:
            return getattr(self.state, key, default)
    
    def _set_state_value(self, key: str, value):
        if hasattr(self.state, 'get'):
            self.state[key] = value
        else:
            setattr(self.state, key, value)
    
    def _validar_disciplina(self, disciplina: str) -> str:
        if not disciplina:
            return "Direito Constitucional"
        if disciplina in MATERIAS_OPCOES:
            return disciplina
        disciplina_lower = disciplina.lower()
        for opcao in MATERIAS_OPCOES:
            if disciplina_lower in opcao.lower() or opcao.lower() in disciplina_lower:
                return opcao
        self.logger.warning(f"Disciplina '{disciplina}' não reconhecida, usando Direito Constitucional")
        return "Direito Constitucional"
    
    def _processar_resultado_question_crew(self, result):
        try:
            from ..models.crew_outputs import QuestionCrewOutput
            if hasattr(result, 'raw'):
                raw_text = result.raw
            else:
                raw_text = str(result)
            json_data = self._extrair_json_de_texto(raw_text)
            if json_data:
                default_data = {
                    "id_materia": json_data.get("id_materia", "GERAL"),
                    "disciplina": json_data.get("disciplina", "Direito Civil"),
                    "texto_apoio": json_data.get("texto_apoio", "Texto de apoio gerado"),
                    "tipo_texto_apoio": json_data.get("tipo_texto_apoio", "situação hipotética"),
                    "perguntas": json_data.get("perguntas", ["Pergunta exemplo"]),
                    "topicos_avaliacao": json_data.get("topicos_avaliacao", [])
                }
                return QuestionCrewOutput.model_validate(default_data)
            else:
                self.logger.warning("Não foi possível extrair JSON válido da Question Crew")
                return QuestionCrewOutput(
                    id_materia="GERAL",
                    disciplina="Direito Civil",
                    texto_apoio="Texto de apoio não disponível",
                    tipo_texto_apoio="situação hipotética",
                    perguntas=["Pergunta não disponível"]
                )
        except Exception as e:
            self.logger.error(f"Erro ao processar resultado da Question Crew: {str(e)}")
            return QuestionCrewOutput(
                id_materia="GERAL",
                disciplina="Direito Civil",
                texto_apoio="Erro na geração do texto de apoio",
                tipo_texto_apoio="situação hipotética",
                perguntas=["Erro na geração da pergunta"]
            )
    
    def _processar_resultado_answer_crew(self, result):
        try:
            from ..models.crew_outputs import AnswerCrewOutput
            if hasattr(result, 'raw'):
                raw_text = result.raw
            else:
                raw_text = str(result)
            json_data = self._extrair_json_de_texto(raw_text)
            if json_data:
                default_data = {
                    "question_crew_id": "quest_" + str(hash(str(json_data)) % 10000),
                    "padrao_resposta": json_data.get("padrao_resposta", "Padrão de resposta geral")
                }
                return AnswerCrewOutput.model_validate(default_data)
            else:
                self.logger.warning("Não foi possível extrair JSON válido da Answer Crew")
                return AnswerCrewOutput(
                    question_crew_id="quest_default",
                    padrao_resposta="Padrão de resposta não disponível"
                )
        except Exception as e:
            self.logger.error(f"Erro ao processar resultado da Answer Crew: {str(e)}")
            return AnswerCrewOutput(
                question_crew_id="quest_error",
                padrao_resposta="Erro na geração do padrão de resposta"
            )
    
    def _extrair_json_de_texto(self, texto: str):
        import re
        try:
            return json.loads(texto)
        except:
            pass
        json_pattern = r'```(?:json)?\s*(\{[\s\S]*?\})\s*```'
        matches = re.findall(json_pattern, texto)
        for match in matches:
            try:
                return json.loads(match)
            except:
                continue
        json_pattern = r'(\{[\s\S]*\})'
        matches = re.findall(json_pattern, texto)
        for match in matches:
            try:
                return json.loads(match)
            except:
                continue
        return None
    
    def _create_dummy_question_output(self):
        class DummyQuestionOutput:
            def __init__(self):
                self.disciplina = "Direito Civil"
                self.texto_apoio = "Texto de apoio não disponível"
                self.perguntas = ["Pergunta exemplo não disponível"]
                self.topicos_avaliacao = ["Tópico exemplo"]
            def model_dump(self):
                return {
                    "disciplina": self.disciplina,
                    "texto_apoio": self.texto_apoio,
                    "perguntas": self.perguntas,
                    "topicos_avaliacao": self.topicos_avaliacao
                }
        return DummyQuestionOutput()
    
    def _create_dummy_answer_output(self):
        class DummyAnswerOutput:
            def __init__(self):
                self.padrao_resposta = "Padrão de resposta não disponível"
            def model_dump(self):
                return {
                    "padrao_resposta": self.padrao_resposta
                }
        return DummyAnswerOutput()
    
    def _create_dummy_formatter_output(self):
        return self._create_questao_juridica_fallback()
    
    def _create_questao_juridica_fallback(self):
        from ..models.final_output import QuestaoJuridica
        from ..models.base import TipoQuestao
        question_output = self._get_state_value("question_output", None)
        answer_output = self._get_state_value("answer_output", None)
        # Os quesitos fixos e critérios já são definidos de forma centralizada no formatador determinístico
        return QuestaoJuridica(
            id_questao="quest_fallback",
            id_materia=self._get_state_value("id_materia", "GERAL"),
            disciplina=self._get_state_value("disciplina", "Direito Civil"),
            tipo_questao=TipoQuestao.PADRAO,
            texto_apoio=question_output.texto_apoio if question_output and hasattr(question_output, 'texto_apoio') else "Texto de apoio não disponível",
            tipo_texto_apoio=question_output.tipo_texto_apoio if question_output and hasattr(question_output, 'tipo_texto_apoio') else "situação hipotética",
            perguntas=question_output.perguntas if question_output and hasattr(question_output, 'perguntas') else ["Pergunta não disponível"],
            padrao_resposta=answer_output.padrao_resposta if answer_output and hasattr(answer_output, 'padrao_resposta') else "Padrão de resposta fallback",
            topicos_avaliacao=[],
            quesitos_fixos=None,  # Deixe para o formatador determinístico definir corretamente
            quesitos_especificos=[],
            validacao_estrutural=False
        )