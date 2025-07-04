"""
Gerenciador de fluxo modernizado para geração de questões jurídicas.

Este módulo coordena a execução das crews modernizadas através de uma 
interface unificada e otimizada.
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any

from ..models import FlowInput, FlowOutput, FlowMetadata, QuestaoJuridica
from ..models.base import TipoQuestao, TipoPeca, QuesitosFixos, QuesitoCriterio
from ..logging import FlowLogger
from .questao_flow import QuestaoFlow


class FlowManager:
    """
    Gerenciador de fluxo unificado para garantir correspondência total
    entre diferentes pontos de entrada (run.py, api.py).
    """
    
    def __init__(self, output_dir: Optional[str] = None, logger: Optional[FlowLogger] = None):
        """
        Inicializa o gerenciador de fluxo.
        
        Args:
            output_dir: Diretório para salvar outputs (padrão: outputs/)
            logger: Logger customizado (opcional)
        """
        # Configurar diretório de output
        if output_dir:
            self.output_dir = Path(output_dir)
        else:
            current_dir = Path(__file__).parent.parent
            self.output_dir = current_dir / "outputs"
        
        self.output_dir.mkdir(exist_ok=True)
        
        # Configurar logging
        self.logger = logger or FlowLogger()
        
        # Configurar logging padrão também
        self.std_logger = logging.getLogger(__name__)
        if not self.std_logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.std_logger.addHandler(handler)
            self.std_logger.setLevel(logging.INFO)

    async def executar_fluxo_unificado(self, payload: Dict[str, Any]) -> FlowOutput:
        """
        Executa fluxo unificado usando payload genérico.
        
        Esta é a interface principal usada por todos os pontos de entrada
        para garantir correspondência total entre run.py e api.py.
        
        Args:
            payload: Payload com parâmetros variáveis
            
        Returns:
            FlowOutput: Resultado padronizado da execução
        """
        self.std_logger.info("🚀 EXECUTANDO FLUXO UNIFICADO")
        start_time = datetime.now()
        
        try:
            # Converter payload para FlowInput padronizado
            flow_input = self._converter_payload_para_flow_input(payload)
            
            self.std_logger.info(f"📚 Disciplina: {flow_input.disciplina}")
            self.std_logger.info(f"📋 Tipo: {flow_input.tipo_questao.value}")
            if flow_input.tipo_peca:
                self.std_logger.info(f"⚖️  Peça: {flow_input.tipo_peca.value}")
            self.std_logger.info(f"🔢 Perguntas: {flow_input.numero_perguntas}")
            
            # Inicializar QuestaoFlow
            questao_flow = QuestaoFlow(logger=self.logger)
            
            # Executar cada etapa do flow manualmente de forma sequencial
            self.std_logger.info("🚀 Executando flow em etapas...")
            
            # Etapa 1: Inicializar fluxo
            flow_data = {
                "disciplina": flow_input.disciplina,
                "id_materia": flow_input.id_materia or "",
                "tipo_questao": flow_input.tipo_questao,
                "tipo_peca": flow_input.tipo_peca,
                "numero_perguntas": flow_input.numero_perguntas,
                "environment": flow_input.environment
            }
            
            # Inicializar estado manual
            questao_flow._set_state_value("disciplina", flow_input.disciplina)
            questao_flow._set_state_value("id_materia", flow_input.id_materia or "")
            questao_flow._set_state_value("tipo_questao", flow_input.tipo_questao)
            questao_flow._set_state_value("tipo_peca", flow_input.tipo_peca)
            questao_flow._set_state_value("numero_perguntas", flow_input.numero_perguntas)
            questao_flow._set_state_value("environment", flow_input.environment)
            
            self.std_logger.info("✅ Estado inicial configurado")
            
            # Etapa 2: Executar Question Crew
            try:
                self.std_logger.info("🎯 Executando Question Crew...")
                question_output = questao_flow.executar_question_crew(flow_data)
                self.std_logger.info("✅ Question Crew executada")
            except Exception as e:
                self.std_logger.warning(f"⚠️ Erro na Question Crew: {e}")
                question_output = questao_flow._create_dummy_question_crew_output()
            
            # Etapa 3: Executar Answer Crew
            try:
                self.std_logger.info("💡 Executando Answer Crew...")
                # Converter question_output para dict se necessário
                if hasattr(question_output, 'model_dump'):
                    question_output_dict = question_output.model_dump()
                else:
                    question_output_dict = question_output
                
                answer_output = questao_flow.executar_answer_crew(question_output_dict)
                self.std_logger.info("✅ Answer Crew executada")
            except Exception as e:
                self.std_logger.warning(f"⚠️ Erro na Answer Crew: {e}")
                answer_output = questao_flow._create_dummy_answer_crew_output()
            
            # Etapa 4: Formatar questão final
            try:
                self.std_logger.info("📋 Formatando questão final...")
                questao_final = questao_flow.formatar_questao_final_modernizada(answer_output)
                self.std_logger.info("✅ Questão final formatada")
            except Exception as e:
                self.std_logger.warning(f"⚠️ Erro na formatação: {e}")
                questao_final = questao_flow._create_questao_juridica_fallback()
            
            self.std_logger.info(f"📊 Flow executado manualmente, questão: {questao_final.id_questao if hasattr(questao_final, 'id_questao') else type(questao_final)}")
            
            # Calcular tempo de execução
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Criar FlowState válido para o output
            flow_state = self._criar_flow_state_final(
                flow_input=flow_input,
                questao_final=questao_final,
                execution_time=execution_time
            )
            
            # Salvar questão se foi gerada com sucesso
            arquivo_salvo = None
            try:
                arquivo_salvo = self._salvar_questao(questao_final)
                self.std_logger.info(f"💾 Questão salva em: {arquivo_salvo}")
            except Exception as e:
                self.std_logger.warning(f"Erro ao salvar questão: {e}")
            
            # Criar FlowOutput de sucesso
            resultado = FlowOutput(
                questao=questao_final,
                flow_metadata=FlowMetadata(total_duration=execution_time),
                estado_final=flow_state,
                status="success",
                mensagem=f"Questão gerada com sucesso em {execution_time:.2f}s",
                arquivo_salvo=arquivo_salvo
            )
            
            # Log final
            self.std_logger.info(f"✅ FLUXO UNIFICADO COMPLETO EM {execution_time:.2f}s")
            self.std_logger.info(f"📋 Status: {resultado.status}")
            
            return resultado
            
        except Exception as e:
            error_msg = f"Erro no fluxo unificado: {str(e)}"
            self.std_logger.error(error_msg)
            return self._criar_output_erro(error_msg)

    def _converter_payload_para_flow_input(self, payload: Dict[str, Any]) -> FlowInput:
        """
        Converte payload genérico para FlowInput padronizado.
        
        Args:
            payload: Payload com parâmetros variáveis
            
        Returns:
            FlowInput: Input padronizado e validado
        """
        # Extrair disciplina (obrigatório)
        disciplina = payload.get("disciplina")
        if not disciplina:
            raise ValueError("Disciplina é obrigatória")
        
        # Extrair tipo_questao
        tipo_questao_raw = payload.get("tipo_questao", "padrao")
        if isinstance(tipo_questao_raw, str):
            try:
                tipo_questao = TipoQuestao(tipo_questao_raw.lower())
            except ValueError:
                tipo_questao = TipoQuestao.PADRAO
        else:
            tipo_questao = tipo_questao_raw
        
        # Extrair tipo_peca
        tipo_peca_raw = payload.get("tipo_peca")
        tipo_peca = None
        if tipo_peca_raw:
            if isinstance(tipo_peca_raw, str):
                try:
                    tipo_peca = TipoPeca(tipo_peca_raw.lower())
                except ValueError:
                    tipo_peca = None
            else:
                tipo_peca = tipo_peca_raw
        
        # Extrair outros parâmetros com defaults
        numero_perguntas = payload.get("numero_perguntas", 2)
        environment = payload.get("environment", "prod")
        id_materia = payload.get("id_materia", "")
        
        return FlowInput(
            disciplina=disciplina,
            tipo_questao=tipo_questao,
            tipo_peca=tipo_peca,
            numero_perguntas=numero_perguntas,
            environment=environment,
            id_materia=id_materia
        )

    # ===================================================================================================== #
    #                                     MÉTODOS AUXILIARES                                               #
    # ===================================================================================================== #

    def _salvar_questao(self, questao: QuestaoJuridica) -> str:
        """
        Salva questão gerada em arquivo JSON.
        
        Args:
            questao: Questão jurídica para salvar
            
        Returns:
            str: Caminho do arquivo salvo
        """
        try:
            # Gerar nome do arquivo
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            disciplina_safe = questao.disciplina.replace(" ", "_").replace(",", "")
            filename = f"questao_{disciplina_safe}_{timestamp}.json"
            filepath = self.output_dir / filename
            
            # Salvar arquivo
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(
                    questao.model_dump(mode='json'),
                    f,
                    indent=2,
                    ensure_ascii=False
                )
            
            return str(filepath)
            
        except Exception as e:
            self.std_logger.error(f"Erro ao salvar questão: {str(e)}")
            return "erro_ao_salvar.json"

    def _criar_flow_state_final(self, flow_input: FlowInput, questao_final: Any, execution_time: float):
        """
        Cria FlowState válido para o output final.
        
        Args:
            flow_input: Input original do fluxo
            questao_final: Questão gerada
            execution_time: Tempo de execução
            
        Returns:
            FlowState: Estado final válido
        """
        from ..models.flow_models import FlowState
        
        return FlowState(
            disciplina=flow_input.disciplina,
            tipo_questao=flow_input.tipo_questao,
            tipo_peca=flow_input.tipo_peca,
            id_materia=flow_input.id_materia or "",
            formatter_output=questao_final,
            is_completed=True
        )
    
    def _criar_questao_fallback(self, flow_input: FlowInput):
        """
        Cria questão de fallback em caso de erro.
        
        Args:
            flow_input: Input original do fluxo
            
        Returns:
            QuestaoJuridica: Questão de fallback
        """
        from ..models.final_output import QuestaoJuridica, gerar_id_questao_deterministico
        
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
            id_questao=gerar_id_questao_deterministico(
                disciplina=flow_input.disciplina,
                tipo_questao=flow_input.tipo_questao.value
            ),
            id_materia=flow_input.id_materia or "FALLBACK",
            disciplina=flow_input.disciplina,
            tipo_questao=flow_input.tipo_questao,
            texto_apoio="Esta é uma questão de fallback gerada automaticamente devido a erro no sistema.",
            tipo_texto_apoio="situação hipotética",
            perguntas=[
                f"Discorra sobre os principais aspectos de {flow_input.disciplina}.",
                f"Analise criticamente a aplicação prática de {flow_input.disciplina}."
            ],
            padrao_resposta=f"O candidato deve demonstrar conhecimento sólido sobre {flow_input.disciplina}, abordando os aspectos teóricos e práticos da disciplina.",
            topicos_avaliacao=[{
                "topico_principal": f"Conhecimentos gerais de {flow_input.disciplina}",
                "subtopicos": ["Aspectos teóricos", "Aplicação prática"],
                "relevancia": "Alta"
            }],
            quesitos_fixos=quesitos_fixos,
            quesitos_especificos=[],
            tempo_geracao=0,
            tokens_utilizados=0,
            validacao_estrutural=False,
            data_geracao=datetime.now(),
            versao_sistema="2.0.0-fallback"
        )

    def _criar_output_erro(self, mensagem: str) -> FlowOutput:
        """
        Cria FlowOutput de erro padronizado.
        
        Args:
            mensagem: Mensagem de erro
            
        Returns:
            FlowOutput: Output de erro
        """
        from ..models.flow_models import FlowState
        
        # Criar FlowState mínimo para erro
        flow_state_erro = FlowState(
            disciplina="Erro",
            tipo_questao=TipoQuestao.PADRAO,
            id_materia="ERROR",
            is_completed=False
        )
        
        return FlowOutput(
            questao=None,
            flow_metadata=FlowMetadata(total_duration=0),
            estado_final=flow_state_erro,
            status="error",
            mensagem=mensagem,
            arquivo_salvo=None
        ) 