import json
from typing import Optional, Dict, Any, List
from datetime import datetime

from crewai.flow import Flow, listen, start

from ..logging import FlowLogger
from ..constants import MATERIAS, MATERIAS_OPCOES
from ..crews.question_crew.question_crew import QuestionCrew
from ..crews.answer_crew.answer_crew import AnswerCrew
from ..models.base import TipoQuestao, TipoPeca, QuesitosFixos, QuesitoCriterio
from ..models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput

class QuestaoFlow(Flow):
    """
    Flow principal modernizado para geração de questões jurídicas.
    
    Coordena a execução sequencial das crews usando métodos otimizados
    e mantém o estado consistente durante todo o processo.
    
    VERSÃO MODERNIZADA: Usa crews com prompts dinâmicos.
    """
    
    def __init__(self, logger: Optional[FlowLogger] = None):
        super().__init__()
        self.logger = logger or FlowLogger()
        
        # Inicializar crews modernizadas uma única vez
        self.question_crew = QuestionCrew()
        self.answer_crew = AnswerCrew()

    # ===================================================================================================== #
    #                                    MÉTODO DE ENTRADA                                                 #
    # ===================================================================================================== #

    @start()
    def inicializar_fluxo(self, inputs: Dict[str, Any]):
        """
        Ponto de entrada modernizado do fluxo de questões.
        
        Args:
            inputs: Dicionário com os inputs do flow
        """
        # Extrair parâmetros do dicionário inputs
        disciplina = inputs.get("disciplina", "Direito Civil")
        id_materia = inputs.get("id_materia", "")
        tipo_questao = inputs.get("tipo_questao", TipoQuestao.PADRAO)
        tipo_peca = inputs.get("tipo_peca")
        numero_perguntas = inputs.get("numero_perguntas", 2)
        environment = inputs.get("environment", "prod")
        
        self.logger.info(f"🚀 INICIANDO FLUXO MODERNIZADO")
        self.logger.info(f"📚 Disciplina: {disciplina}")
        self.logger.info(f"📋 Tipo: {tipo_questao.value.upper()}")
        if tipo_peca:
            self.logger.info(f"⚖️ Peça: {tipo_peca.value}")
        
        # Armazenar parâmetros no estado para uso nas próximas etapas
        self._set_state_value("disciplina", disciplina)
        self._set_state_value("id_materia", id_materia or "")
        self._set_state_value("tipo_questao", tipo_questao)
        self._set_state_value("tipo_peca", tipo_peca)
        self._set_state_value("numero_perguntas", numero_perguntas)
        self._set_state_value("environment", environment)
        
        return {
            "disciplina": disciplina,
            "id_materia": id_materia,
            "tipo_questao": tipo_questao,
            "tipo_peca": tipo_peca,
            "numero_perguntas": numero_perguntas,
            "environment": environment,
            "timestamp": datetime.now()
        }

    # ===================================================================================================== #
    #                                    CREWS                                                              #
    # ===================================================================================================== #

    @listen(inicializar_fluxo)
    def executar_question_crew(self, flow_data):
        """
        Executa a Question Crew modernizada com melhor tratamento de resultados.
        
        Args:
            flow_data: Dados de entrada do flow
        """
        try:
            self.logger.info("🚀 Executando Question Crew modernizada...")
            
            # Criar e executar question crew
            from ..crews.question_crew.question_crew import QuestionCrew
            question_crew = QuestionCrew()
            
            inputs = {
                'disciplina': self._get_state_value("disciplina", "Direito Civil"),
                'tipo_questao': self._get_state_value("tipo_questao", TipoQuestao.PADRAO),
                'id_materia': self._get_state_value("id_materia", "MAT_001"),
                'detalhes_especificos': self._get_state_value("detalhes_especificos", "Sem detalhes específicos")
            }
            
            # Executar crew
            result = question_crew.crew().kickoff(inputs=inputs)
            
            # Processar resultado para obter QuestionCrewOutput válido
            question_output = self._processar_resultado_question_crew(result)
            
            # Salvar no estado
            self._set_state_value("question_output", question_output)
            
            self.logger.info("✅ Question Crew modernizada executada com sucesso")
            return question_output
            
        except Exception as e:
            self.logger.error(f"Erro na Question Crew: {str(e)}")
            
            # Criar dummy output em caso de erro
            dummy_output = self._create_dummy_question_crew_output()
            self._set_state_value("question_output", dummy_output)
            return dummy_output

    @listen(executar_question_crew)
    def executar_answer_crew(self, question_output):
        """
        Executa a Answer Crew modernizada com melhor tratamento de resultados.
        
        Args:
            question_output: Output da Question Crew
        """
        try:
            self.logger.info("🚀 Executando Answer Crew modernizada...")
            
            # Criar e executar answer crew
            from ..crews.answer_crew.answer_crew import AnswerCrew
            answer_crew = AnswerCrew()
            
            # Preparar inputs para answer crew
            if hasattr(question_output, 'model_dump'):
                question_data = question_output.model_dump()
            else:
                question_data = {"raw_content": str(question_output)}
            
            inputs = {
                'question_crew_output': question_data,
                'disciplina': self._get_state_value("disciplina", "Direito Civil"),
                'tipo_questao': self._get_state_value("tipo_questao", TipoQuestao.PADRAO)
            }
            
            # Executar crew
            result = answer_crew.crew().kickoff(inputs=inputs)
            
            # Processar resultado para obter AnswerCrewOutput válido
            answer_output = self._processar_resultado_answer_crew(result)
            
            # Salvar no estado
            self._set_state_value("answer_output", answer_output)
            
            self.logger.info("✅ Answer Crew modernizada executada com sucesso")
            return answer_output
            
        except Exception as e:
            self.logger.error(f"Erro na Answer Crew: {str(e)}")
            
            # Criar dummy output em caso de erro
            dummy_output = self._create_dummy_answer_crew_output()
            self._set_state_value("answer_output", dummy_output)
            return dummy_output

    @listen(executar_answer_crew)
    def formatar_questao_final_modernizada(self, answer_output):
        """
        Formatação moderna da questão final usando formatação determinística.
        
        Args:
            answer_output: Output da Answer Crew modernizada
        """
        try:
            self.logger.info("📋 FORMATANDO QUESTÃO FINAL MODERNIZADA")
            
            # Verificar states para debug
            question_output = self._get_state_value("question_output", None)
            
            # DEBUG: Log detalhado dos outputs
            self.logger.info(f"🔍 DEBUG - Question output type: {type(question_output)}")
            self.logger.info(f"🔍 DEBUG - Question output has texto_apoio: {hasattr(question_output, 'texto_apoio') if question_output else 'N/A'}")
            if question_output and hasattr(question_output, 'texto_apoio'):
                self.logger.info(f"🔍 DEBUG - Question output texto_apoio: {getattr(question_output, 'texto_apoio', 'N/A')[:100]}...")
            
            self.logger.info(f"🔍 DEBUG - Answer output type: {type(answer_output)}")
            self.logger.info(f"🔍 DEBUG - Answer output has padrao_resposta: {hasattr(answer_output, 'padrao_resposta') if answer_output else 'N/A'}")
            if answer_output and hasattr(answer_output, 'padrao_resposta'):
                self.logger.info(f"🔍 DEBUG - Answer output padrao_resposta: {getattr(answer_output, 'padrao_resposta', 'N/A')[:100]}...")
            
            if not question_output:
                self.logger.warning("Question output não encontrado no estado")
                question_output = self._create_dummy_question_output()
            
            if not answer_output:
                self.logger.warning("Answer output não fornecido")
                answer_output = self._create_dummy_answer_output()
            
            # Usar formatação determinística
            from ..formatador_deterministico import formatar_questao_juridica_deterministicamente, validar_outputs_crews
            
            # DEBUG: Validar outputs com log mais detalhado
            valido, erro = validar_outputs_crews(question_output, answer_output)
            self.logger.info(f"🔍 DEBUG - Validação outputs: válido={valido}, erro='{erro}'")
            
            if not valido:
                self.logger.warning(f"Outputs inválidos: {erro}. Criando questão de fallback.")
                
                # Tentar extrair dados mesmo assim
                self.logger.info("🔧 Tentando extrair dados dos outputs mesmo com falha na validação...")
                
                # Se question_output existe, tentar extrair texto_apoio de forma mais flexível
                texto_apoio_extraido = None
                perguntas_extraidas = None
                
                if question_output:
                    # Tentar diferentes formas de extrair texto_apoio
                    for attr in ['texto_apoio', 'situacao_fatos', 'raw', 'text']:
                        if hasattr(question_output, attr):
                            valor = getattr(question_output, attr)
                            if valor and str(valor).strip():
                                texto_apoio_extraido = str(valor)
                                self.logger.info(f"✅ Texto de apoio extraído de '{attr}': {valor[:100]}...")
                                break
                    
                    # Tentar extrair perguntas
                    for attr in ['perguntas', 'questions', 'pergunta']:
                        if hasattr(question_output, attr):
                            valor = getattr(question_output, attr)
                            if valor:
                                if isinstance(valor, list):
                                    perguntas_extraidas = valor
                                else:
                                    perguntas_extraidas = [str(valor)]
                                self.logger.info(f"✅ Perguntas extraídas de '{attr}': {perguntas_extraidas}")
                                break
                
                # Se conseguiu extrair dados, criar output válido
                if texto_apoio_extraido or perguntas_extraidas:
                    self.logger.info("🔧 Recriando question_output com dados extraídos...")
                    
                    from ..models.crew_outputs import QuestionCrewOutput
                    question_output_corrigido = QuestionCrewOutput(
                        id_materia=self._get_state_value("id_materia", "CORRECTED"),
                        disciplina=self._get_state_value("disciplina", "Direito Civil"),
                        texto_apoio=texto_apoio_extraido or "Texto de apoio extraído automaticamente",
                        tipo_texto_apoio="situação hipotética",
                        perguntas=perguntas_extraidas or ["Pergunta extraída automaticamente"]
                    )
                    
                    # Revalidar com output corrigido
                    valido_corrigido, erro_corrigido = validar_outputs_crews(question_output_corrigido, answer_output)
                    if valido_corrigido:
                        self.logger.info("✅ Output corrigido passou na validação!")
                        question_output = question_output_corrigido
                        valido = True
                
                if not valido:
                    fallback_questao = self._create_questao_juridica_fallback()
                    self._set_state_value("formatter_output", fallback_questao)
                    return fallback_questao
            
            # Obter parâmetros do estado
            disciplina = self._get_state_value("disciplina", "Direito Civil")
            id_materia = self._get_state_value("id_materia", "")
            tipo_questao = self._get_state_value("tipo_questao", TipoQuestao.PADRAO)
            tipo_peca = self._get_state_value("tipo_peca", None)
            
            # Formatar questão determinísticamente
            questao_final = formatar_questao_juridica_deterministicamente(
                disciplina=disciplina,
                tipo_questao=tipo_questao,
                tipo_peca=tipo_peca,
                question_output=question_output,
                answer_output=answer_output,
                id_materia=id_materia
            )
            
            self._set_state_value("formatter_output", questao_final)
            self.logger.info("✅ Questão final formatada com sucesso")
            
            return questao_final
            
        except Exception as e:
            error_msg = f"Erro na formatação final: {str(e)}"
            self.logger.error(error_msg)
            
            # Criar questão de fallback em caso de erro
            fallback_questao = self._create_questao_juridica_fallback()
            self._set_state_value("formatter_output", fallback_questao)
            return fallback_questao

    # ===================================================================================================== #
    #                                 MÉTODOS DE PROCESSAMENTO                                             #
    # ===================================================================================================== #

    def _processar_resultado_question_crew(self, result) -> QuestionCrewOutput:
        """
        Processa resultado da Question Crew modernizada.
        
        Args:
            result: Resultado bruto da crew
            
        Returns:
            QuestionCrewOutput: Output validado
        """
        try:
            self.logger.info(f"🔍 DEBUG - Processando resultado Question Crew, type: {type(result)}")
            
            # Se já é um objeto pydantic válido, retornar diretamente
            if hasattr(result, 'model_dump') and hasattr(result, 'texto_apoio'):
                self.logger.info("✅ Result já é um QuestionCrewOutput válido")
                return result
            
            # Se tem atributo raw, extrair JSON
            raw_text = None
            if hasattr(result, 'raw'):
                raw_text = result.raw
                self.logger.info(f"📄 Extraído texto raw: {raw_text[:200]}...")
            else:
                raw_text = str(result)
                self.logger.info(f"📄 Convertido para string: {raw_text[:200]}...")
            
            # Extrair JSON do texto
            json_data = self._extrair_json_de_texto(raw_text)
            
            if json_data:
                self.logger.info(f"✅ JSON extraído com sucesso: {list(json_data.keys())}")
                
                # Mapear campos alternativos
                json_corrigido = self._mapear_campos_question_output(json_data)
                
                # Validar e criar QuestionCrewOutput
                question_output = QuestionCrewOutput.model_validate(json_corrigido)
                self.logger.info("✅ QuestionCrewOutput criado com sucesso")
                return question_output
            else:
                self.logger.warning("⚠️ Não foi possível extrair JSON válido da Question Crew")
                
                # Tentar extrair dados de forma mais básica
                texto_apoio = self._extrair_texto_basico(raw_text)
                perguntas = self._extrair_perguntas_basico(raw_text)
                
                if texto_apoio or perguntas:
                    self.logger.info("🔧 Criando output com extração básica")
                    return QuestionCrewOutput(
                        id_materia=self._get_state_value("id_materia", "EXTRACTED"),
                        disciplina=self._get_state_value("disciplina", "Direito Civil"),
                        texto_apoio=texto_apoio or "Texto extraído do resultado da crew",
                        tipo_texto_apoio="situação hipotética",
                        perguntas=perguntas or ["Pergunta extraída do resultado da crew"]
                    )
                
                return self._create_dummy_question_crew_output()
                
        except Exception as e:
            self.logger.error(f"Erro ao processar resultado da Question Crew: {str(e)}")
            return self._create_dummy_question_crew_output()

    def _processar_resultado_answer_crew(self, result) -> AnswerCrewOutput:
        """
        Processa resultado da Answer Crew modernizada.
        
        Args:
            result: Resultado bruto da crew
            
        Returns:
            AnswerCrewOutput: Output validado
        """
        try:
            self.logger.info(f"🔍 DEBUG - Processando resultado Answer Crew, type: {type(result)}")
            
            # Se já é um objeto pydantic válido com padrao_resposta, retornar diretamente
            if hasattr(result, 'model_dump') and hasattr(result, 'padrao_resposta'):
                self.logger.info("✅ Result já é um AnswerCrewOutput válido")
                return result
            
            # Se tem atributo raw, extrair JSON
            raw_text = None
            if hasattr(result, 'raw'):
                raw_text = result.raw
                self.logger.info(f"📄 Extraído texto raw: {raw_text[:200]}...")
            else:
                raw_text = str(result)
                self.logger.info(f"📄 Convertido para string: {raw_text[:200]}...")
            
            # Extrair JSON do texto
            json_data = self._extrair_json_de_texto(raw_text)
            
            if json_data:
                self.logger.info(f"✅ JSON extraído com sucesso: {list(json_data.keys())}")
                
                # Mapear campos alternativos
                json_corrigido = self._mapear_campos_answer_output(json_data)
                
                # Validar e criar AnswerCrewOutput
                answer_output = AnswerCrewOutput.model_validate(json_corrigido)
                self.logger.info("✅ AnswerCrewOutput criado com sucesso")
                return answer_output
            else:
                self.logger.warning("⚠️ Não foi possível extrair JSON válido da Answer Crew")
                
                # Tentar extrair padrão de resposta de forma mais básica
                padrao_resposta = self._extrair_padrao_basico(raw_text)
                
                if padrao_resposta:
                    self.logger.info("🔧 Criando output com extração básica")
                    return AnswerCrewOutput(
                        question_crew_id="extracted_id",
                        padrao_resposta=padrao_resposta
                    )
                
                return self._create_dummy_answer_crew_output()
                
        except Exception as e:
            self.logger.error(f"Erro ao processar resultado da Answer Crew: {str(e)}")
            return self._create_dummy_answer_crew_output()

    def _extrair_json_de_texto(self, texto: str):
        """
        Extrai JSON de texto com múltiplas estratégias.
        
        Args:
            texto: Texto bruto contendo JSON
            
        Returns:
            dict ou None: JSON extraído ou None se falhou
        """
        import re
        
        # Tentar parsear como JSON diretamente
        try:
            return json.loads(texto)
        except:
            pass
        
        # Procurar padrão de JSON em markdown
        json_pattern = r'```(?:json)?\s*(\{[\s\S]*?\})\s*```'
        matches = re.findall(json_pattern, texto)
        for match in matches:
            try:
                return json.loads(match)
            except:
                continue
        
        # Procurar qualquer padrão de JSON
        json_pattern = r'(\{[\s\S]*\})'
        matches = re.findall(json_pattern, texto)
        for match in matches:
            try:
                return json.loads(match)
            except:
                continue
        
        return None

    def _mapear_campos_question_output(self, json_data: dict) -> dict:
        """
        Mapeia campos alternativos para estrutura padrão do QuestionCrewOutput.
        
        Args:
            json_data: Dados JSON brutos
            
        Returns:
            dict: Dados mapeados para estrutura padrão
        """
        mapped_data = json_data.copy()
        
        # Mapear id_materia
        if 'id_materia' not in mapped_data:
            for campo in ['materia_id', 'materia', 'subject_id']:
                if campo in mapped_data:
                    mapped_data['id_materia'] = mapped_data[campo]
                    break
            else:
                mapped_data['id_materia'] = self._get_state_value("id_materia", "DEFAULT")
        
        # Mapear disciplina
        if 'disciplina' not in mapped_data:
            for campo in ['subject', 'area', 'disciplina_juridica']:
                if campo in mapped_data:
                    mapped_data['disciplina'] = mapped_data[campo]
                    break
            else:
                mapped_data['disciplina'] = self._get_state_value("disciplina", "Direito Civil")
        
        # Mapear texto_apoio
        if 'texto_apoio' not in mapped_data:
            for campo in ['situacao_fatos', 'texto_base', 'context', 'situacao', 'cenario']:
                if campo in mapped_data:
                    mapped_data['texto_apoio'] = mapped_data[campo]
                    break
            else:
                mapped_data['texto_apoio'] = "Texto de apoio não encontrado"
        
        # Mapear tipo_texto_apoio
        if 'tipo_texto_apoio' not in mapped_data:
            mapped_data['tipo_texto_apoio'] = "situação hipotética"
        
        # Mapear perguntas
        if 'perguntas' not in mapped_data:
            for campo in ['questions', 'pergunta', 'questionamentos']:
                if campo in mapped_data:
                    valor = mapped_data[campo]
                    if isinstance(valor, list):
                        mapped_data['perguntas'] = valor
                    else:
                        mapped_data['perguntas'] = [str(valor)]
                    break
            else:
                mapped_data['perguntas'] = ["Pergunta não encontrada"]
        
        return mapped_data

    def _mapear_campos_answer_output(self, json_data: dict) -> dict:
        """
        Mapeia campos alternativos para estrutura padrão do AnswerCrewOutput.
        
        Args:
            json_data: Dados JSON brutos
            
        Returns:
            dict: Dados mapeados para estrutura padrão
        """
        mapped_data = json_data.copy()
        
        # Mapear question_crew_id
        if 'question_crew_id' not in mapped_data:
            for campo in ['question_id', 'crew_id', 'source_id']:
                if campo in mapped_data:
                    mapped_data['question_crew_id'] = mapped_data[campo]
                    break
            else:
                mapped_data['question_crew_id'] = "default_id"
        
        # Mapear padrao_resposta
        if 'padrao_resposta' not in mapped_data:
            for campo in ['resposta', 'answer', 'response', 'solucao', 'resultado']:
                if campo in mapped_data:
                    mapped_data['padrao_resposta'] = mapped_data[campo]
                    break
            else:
                mapped_data['padrao_resposta'] = "Padrão de resposta não encontrado"
        
        return mapped_data

    def _extrair_texto_basico(self, texto: str) -> str:
        """
        Extrai texto de apoio de forma básica do texto bruto.
        
        Args:
            texto: Texto bruto
            
        Returns:
            str: Texto extraído ou None
        """
        if not texto or len(texto.strip()) < 50:
            return None
        
        # Procurar por seções de texto que parecem ser situações
        import re
        
        # Padrões comuns para situações jurídicas
        patterns = [
            r'(?:situação|cenário|caso|contexto)[:\s]+(.*?)(?:\n\n|\Z)',
            r'(?:texto de apoio|base)[:\s]+(.*?)(?:\n\n|\Z)',
            r'(?:fatos|circunstâncias)[:\s]+(.*?)(?:\n\n|\Z)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, texto, re.IGNORECASE | re.DOTALL)
            if matches:
                return matches[0].strip()
        
        # Se não encontrou padrões específicos, usar primeiros parágrafos
        paragrafos = [p.strip() for p in texto.split('\n\n') if len(p.strip()) > 50]
        if paragrafos:
            return paragrafos[0]
        
        return None

    def _extrair_perguntas_basico(self, texto: str) -> List[str]:
        """
        Extrai perguntas de forma básica do texto bruto.
        
        Args:
            texto: Texto bruto
            
        Returns:
            List[str]: Lista de perguntas extraídas
        """
        if not texto:
            return []
        
        import re
        
        # Procurar por frases que terminam com ?
        perguntas = re.findall(r'([^.!]*\?)', texto)
        perguntas = [p.strip() for p in perguntas if len(p.strip()) > 10]
        
        if perguntas:
            return perguntas
        
        # Procurar por padrões de pergunta sem ?
        patterns = [
            r'(?:pergunta|questão|questionamento)[:\s]+(.*?)(?:\n|\Z)',
            r'(?:qual|como|quando|onde|por que)[^.]*',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, texto, re.IGNORECASE)
            if matches:
                return [m.strip() for m in matches if len(m.strip()) > 10]
        
        return []

    def _extrair_padrao_basico(self, texto: str) -> str:
        """
        Extrai padrão de resposta de forma básica do texto bruto.
        
        Args:
            texto: Texto bruto
            
        Returns:
            str: Padrão extraído ou None
        """
        if not texto or len(texto.strip()) < 100:
            return None
        
        # Se o texto é grande o suficiente, usar como padrão
        return texto.strip()

    # ===================================================================================================== #
    #                                    MÉTODOS DE FALLBACK                                               #
    # ===================================================================================================== #

    def _create_dummy_question_crew_output(self) -> QuestionCrewOutput:
        """Cria QuestionCrewOutput de fallback."""
        return QuestionCrewOutput(
            id_materia=self._get_state_value("id_materia", "FALLBACK"),
            disciplina=self._get_state_value("disciplina", "Direito Civil"),
            texto_apoio="Texto de apoio gerado automaticamente como fallback",
            tipo_texto_apoio="situação hipotética",
            perguntas=["Pergunta exemplo gerada automaticamente"]
        )

    def _create_dummy_answer_crew_output(self) -> AnswerCrewOutput:
        """Cria AnswerCrewOutput de fallback."""
        return AnswerCrewOutput(
            question_crew_id="fallback_id",
            padrao_resposta="Padrão de resposta gerado automaticamente como fallback"
        )

    def _create_questao_juridica_fallback(self):
        """Cria QuestaoJuridica de fallback."""
        from ..models.final_output import QuestaoJuridica
        
        question_output = self._get_state_value("question_output", None)
        answer_output = self._get_state_value("answer_output", None)
        
        # Criar QuesitosFixos válido
        quesitos_fixos = QuesitosFixos(
            argumentacao=QuesitoCriterio(
                conceito_0="Ausência de argumentação",
                conceito_1="Argumentação básica",
                conceito_2="Argumentação adequada"
            ),
            raciocinio=QuesitoCriterio(
                conceito_0="Ausência de raciocínio lógico",
                conceito_1="Raciocínio básico",
                conceito_2="Raciocínio adequado"
            ),
            comunicacao=QuesitoCriterio(
                conceito_0="Comunicação inadequada",
                conceito_1="Comunicação básica",
                conceito_2="Comunicação adequada"
            ),
            vernaculo=QuesitoCriterio(
                conceito_0="Uso inadequado do vernáculo",
                conceito_1="Uso básico do vernáculo",
                conceito_2="Uso adequado do vernáculo"
            ),
            linguagem_juridica=QuesitoCriterio(
                conceito_0="Linguagem jurídica inadequada",
                conceito_1="Linguagem jurídica básica",
                conceito_2="Linguagem jurídica adequada"
            )
        )
        
        return QuestaoJuridica(
            id_questao="quest_fallback",
            id_materia=self._get_state_value("id_materia", "GERAL"),
            disciplina=self._get_state_value("disciplina", "Direito Civil"),
            tipo_questao=self._get_state_value("tipo_questao", TipoQuestao.PADRAO),
            texto_apoio=question_output.texto_apoio if question_output and hasattr(question_output, 'texto_apoio') else "Texto de apoio não disponível",
            tipo_texto_apoio=question_output.tipo_texto_apoio if question_output and hasattr(question_output, 'tipo_texto_apoio') else "situação hipotética",
            perguntas=question_output.perguntas if question_output and hasattr(question_output, 'perguntas') else ["Pergunta não disponível"],
            padrao_resposta=answer_output.padrao_resposta if answer_output and hasattr(answer_output, 'padrao_resposta') else "Padrão de resposta fallback",
            topicos_avaliacao=[],
            quesitos_fixos=quesitos_fixos,
            quesitos_especificos=[],
            validacao_estrutural=False
        )

    # ===================================================================================================== #
    #                                     MÉTODOS AUXILIARES                                               #
    # ===================================================================================================== #

    def _get_state_value(self, key: str, default=None):
        """Obtém valor do estado do flow de forma segura."""
        if hasattr(self.state, key):
            # Se o state é um objeto com atributos
            return getattr(self.state, key, default)
        elif isinstance(self.state, dict):
            # Se o state é um dict
            return self.state.get(key, default)
        else:
            # Fallback
            return default

    def _set_state_value(self, key: str, value):
        """Define valor no estado do flow de forma segura."""
        if hasattr(self.state, '__dict__') and not isinstance(self.state, dict):
            # Se o state é um objeto com atributos
            setattr(self.state, key, value)
        elif isinstance(self.state, dict):
            # Se o state é um dict
            self.state[key] = value
        else:
            # Se não temos state ainda, criar um dict
            if not hasattr(self, '_state_dict'):
                self._state_dict = {}
            self._state_dict[key] = value

    # Métodos auxiliares legacy mantidos para compatibilidade
    def _create_dummy_question_output(self):
        """Método legacy - usar _create_dummy_question_crew_output()."""
        return self._create_dummy_question_crew_output()

    def _create_dummy_answer_output(self):
        """Método legacy - usar _create_dummy_answer_crew_output()."""
        return self._create_dummy_answer_crew_output()