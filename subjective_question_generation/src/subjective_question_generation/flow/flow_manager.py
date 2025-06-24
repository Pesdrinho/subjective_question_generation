"""
Gerenciador de fluxo para coordenação e controle de execução.

Este módulo fornece uma interface de alto nível para executar
o fluxo de geração de questões com controle de estado e logging.
"""

import os
import json
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

from ..models.flow_models import FlowState, FlowInput, FlowOutput, FlowMetadata
from ..models.final_output import QuestaoJuridica
from ..models.base import TipoQuestao, TipoPeca
from ..constants import MATERIAS_OPCOES
from ..logging import FlowLogger
from .questao_flow import QuestaoFlow

class FlowManager:
    """
    Gerenciador principal do fluxo de geração de questões.
    
    Fornece interface simplificada para executar o fluxo completo,
    com gerenciamento de estado, logging e salvamento de resultados.
    Suporta todos os tipos de questão: PARECER, PEÇA e PADRÃO.
    """
    
    def __init__(self, 
                 output_dir: str = "outputs",
                 log_level: str = "INFO",
                 save_intermediate: bool = True):
        """
        Inicializa o gerenciador de fluxo.
        
        Args:
            output_dir: Diretório para salvar outputs
            log_level: Nível de logging
            save_intermediate: Se deve salvar estados intermediários
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Configurar logger
        self.logger = FlowLogger(
            log_level=log_level,
            save_intermediate=save_intermediate
        )
        
        # Estatísticas de execução
        self.execution_stats = {
            "total_executions": 0,
            "successful_executions": 0,
            "failed_executions": 0,
            "average_duration": 0.0,
            # Estatísticas por tipo de questão
            "executions_by_type": {
                "parecer": {"total": 0, "success": 0},
                "peca": {"total": 0, "success": 0},
                "padrao": {"total": 0, "success": 0}
            }
        }
    
    async def executar_fluxo(self, input_data: FlowInput) -> FlowOutput:
        """
        Executa o fluxo principal de geração de questões com validação completa.
        
        Args:
            input_data: Dados de entrada para o fluxo
            
        Returns:
            Resultado da execução com questão gerada e metadados
        """
        self.execution_stats["total_executions"] += 1
        
        # Validar entrada
        try:
            input_data = self._validar_entrada(input_data)
        except ValueError as e:
            self.logger.error(f"Erro de validação de entrada: {e}")
            return self._criar_output_erro(str(e))
        
        # Atualizar estatísticas por tipo
        tipo_questao = input_data.tipo_questao.value.lower()
        self.execution_stats["executions_by_type"][tipo_questao]["total"] += 1
        
        # Inicializar estado do fluxo
        flow_state = self._criar_estado_inicial(input_data)
        
        try:
            # Criar flow
            flow = QuestaoFlow(logger=self.logger)
            
            self.logger.info(f"🚀 Iniciando execução do fluxo: {flow_state.state_id}")
            self.logger.info(f"📋 Tipo de questão: {input_data.tipo_questao.value}")
            if input_data.tipo_peca:
                self.logger.info(f"⚖️ Tipo de peça: {input_data.tipo_peca.value}")
            
            # Executar o fluxo
            flow_inputs = {
                "id": flow_state.state_id,
                "disciplina": flow_state.disciplina,
                "id_materia": flow_state.id_materia,
                "tipo_questao": flow_state.tipo_questao.value,
                "tipo_peca": flow_state.tipo_peca.value if flow_state.tipo_peca else None,
                "custom_instructions": flow_state.custom_instructions
            }
            
            result = await flow.kickoff_async(inputs=flow_inputs)
            
            # Obter o estado final do flow após execução
            final_state = flow.state
            
            # Configurar metadata de fim
            if hasattr(final_state, 'metadata') and final_state.metadata:
                final_state.metadata.execution_end = datetime.now()
                if final_state.metadata.execution_start:
                    duration = (final_state.metadata.execution_end - final_state.metadata.execution_start).total_seconds()
                    final_state.metadata.total_duration = duration
                    self._atualizar_estatisticas(duration)
            
            # Processar resultado final
            resultado = self._processar_resultado_final(final_state, result)
            
            # Validar questão se gerada
            if resultado.questao:
                try:
                    self._validar_questao_gerada(resultado.questao, input_data.tipo_questao)
                    arquivo_salvo = self._salvar_questao(resultado.questao)
                    resultado.arquivo_salvo = arquivo_salvo
                except Exception as e:
                    self.logger.warning(f"Questão gerada mas com problemas de validação: {e}")
                    resultado.status = "partial_success"
                    resultado.mensagem += f" (Avisos: {e})"
            
            # Atualizar estatísticas de sucesso
            if resultado.status in ["success", "partial_success"]:
                self.execution_stats["successful_executions"] += 1
                self.execution_stats["executions_by_type"][tipo_questao]["success"] += 1
            
            # Log final
            self.logger.info(f"✅ Fluxo concluído com status: {resultado.status}")
            
            return resultado
            
        except Exception as e:
            # Tratamento de erro
            error_msg = f"Erro na execução do fluxo: {str(e)}"
            self.logger.error(error_msg)
            
            # Tentar obter o estado final
            try:
                final_state = flow.state if 'flow' in locals() else None
            except:
                final_state = None
            
            if not final_state:
                final_state = self._criar_estado_inicial(input_data)
                
            # Marcar como falha
            if hasattr(final_state, 'has_errors'):
                final_state.has_errors = True
            if hasattr(final_state, 'metadata') and final_state.metadata:
                final_state.metadata.execution_end = datetime.now()
            
            # Atualizar estatísticas
            self.execution_stats["failed_executions"] += 1
            
            return FlowOutput(
                questao=None,
                flow_metadata=getattr(final_state, 'metadata', None) or FlowMetadata(),
                estado_final=final_state,
                status="error",
                mensagem=error_msg
            )

    async def executar_fluxo_simplificado(self, 
                                   disciplina: str,
                                   tipo_questao: TipoQuestao = TipoQuestao.PADRAO,
                                   tipo_peca: Optional[TipoPeca] = None,
                                   nivel_complexidade: str = "intermediário",
                                   numero_perguntas: int = 2) -> FlowOutput:
        """
        Executa o fluxo com parâmetros simplificados.
        
        Args:
            disciplina: Disciplina jurídica
            tipo_questao: Tipo de questão (PARECER, PECA, PADRAO)
            tipo_peca: Tipo específico de peça (se tipo_questao for PECA)
            nivel_complexidade: Nível de complexidade
            numero_perguntas: Número de perguntas
            
        Returns:
            Resultado da execução
        """
        input_data = FlowInput(
            disciplina=disciplina,
            tipo_questao=tipo_questao,
            tipo_peca=tipo_peca,
            nivel_complexidade=nivel_complexidade,
            numero_perguntas=numero_perguntas
        )
        
        return await self.executar_fluxo(input_data)

    def _validar_entrada(self, input_data: FlowInput) -> FlowInput:
        """
        Valida e normaliza os dados de entrada.
        
        Args:
            input_data: Dados de entrada
            
        Returns:
            Dados validados e normalizados
            
        Raises:
            ValueError: Se os dados forem inválidos
        """
        # Validar disciplina
        if input_data.disciplina not in MATERIAS_OPCOES:
            raise ValueError(f"Disciplina '{input_data.disciplina}' não é válida. "
                           f"Opções: {', '.join(MATERIAS_OPCOES)}")
        
        # Validar tipo de questão
        if not isinstance(input_data.tipo_questao, TipoQuestao):
            raise ValueError(f"Tipo de questão deve ser uma instância de TipoQuestao")
        
        # Validar tipo de peça se necessário
        if input_data.tipo_questao == TipoQuestao.PECA:
            if not input_data.tipo_peca:
                raise ValueError("Tipo de peça é obrigatório quando tipo_questao é PECA")
            if not isinstance(input_data.tipo_peca, TipoPeca):
                raise ValueError("Tipo de peça deve ser uma instância de TipoPeca")
        elif input_data.tipo_questao != TipoQuestao.PECA and input_data.tipo_peca:
            # Se não é PECA mas foi especificado tipo_peca, limpar
            input_data.tipo_peca = None
        
        # Validar número de perguntas por tipo
        if input_data.tipo_questao == TipoQuestao.PARECER:
            # PARECER sempre tem 3 perguntas
            input_data.numero_perguntas = 3
        elif input_data.tipo_questao == TipoQuestao.PECA:
            # PEÇA sempre tem 1 comando
            input_data.numero_perguntas = 1
        # PADRÃO mantém o número especificado (default 2)
        
        return input_data

    def _validar_questao_gerada(self, questao: QuestaoJuridica, tipo_questao: TipoQuestao):
        """
        Valida a questão gerada conforme o tipo.
        
        Args:
            questao: Questão gerada
            tipo_questao: Tipo esperado da questão
            
        Raises:
            ValueError: Se a questão não atender aos critérios do tipo
        """
        if tipo_questao == TipoQuestao.PARECER:
            # Validar estrutura de PARECER
            if len(questao.perguntas) != 3:
                raise ValueError(f"PARECER deve ter 3 perguntas, encontradas {len(questao.perguntas)}")
            
            # Verificar se tem os 6 quesitos formais
            quesitos_necessarios = {
                "argumentacao", "raciocinio", "comunicacao", 
                "vernaculo", "linguagem_juridica", "cobertura_conteudo"
            }
            quesitos_presentes = set(questao.quesitos_fixos.keys())
            if not quesitos_necessarios.issubset(quesitos_presentes):
                missing = quesitos_necessarios - quesitos_presentes
                raise ValueError(f"PARECER deve ter os 6 quesitos formais. Faltando: {missing}")
        
        elif tipo_questao == TipoQuestao.PECA:
            # Validar estrutura de PEÇA
            if len(questao.perguntas) != 1:
                raise ValueError(f"PEÇA deve ter 1 comando, encontrados {len(questao.perguntas)}")
            
            # Verificar quesitos específicos de peça
            if not questao.quesitos_especificos:
                raise ValueError("PEÇA deve ter quesitos específicos de defesa processual")
        
        elif tipo_questao == TipoQuestao.PADRAO:
            # Validar estrutura PADRÃO
            if len(questao.perguntas) < 1:
                raise ValueError("Questão PADRÃO deve ter pelo menos 1 pergunta")
        
        # Validações gerais
        if not questao.texto_apoio or len(questao.texto_apoio) < 50:
            raise ValueError("Texto de apoio muito curto ou ausente")
        
        if not questao.perguntas_com_respostas:
            raise ValueError("Deve haver pelo menos uma pergunta com resposta")

    def _criar_output_erro(self, mensagem: str) -> FlowOutput:
        """Cria um output de erro padrão."""
        return FlowOutput(
            questao=None,
            flow_metadata=FlowMetadata(),
            estado_final=FlowState(),
            status="error",
            mensagem=mensagem
        )

    def obter_estatisticas(self) -> Dict[str, Any]:
        """
        Retorna estatísticas detalhadas de execução.
        
        Returns:
            Dicionário com estatísticas gerais e por tipo
        """
        success_rate = 0.0
        if self.execution_stats["total_executions"] > 0:
            success_rate = (
                self.execution_stats["successful_executions"] / 
                self.execution_stats["total_executions"]
            )
        
        # Calcular estatísticas por tipo
        stats_by_type = {}
        for tipo, data in self.execution_stats["executions_by_type"].items():
            if data["total"] > 0:
                type_success_rate = data["success"] / data["total"]
            else:
                type_success_rate = 0.0
            
            stats_by_type[tipo] = {
                "total_executions": data["total"],
                "successful_executions": data["success"],
                "failed_executions": data["total"] - data["success"],
                "success_rate": type_success_rate
            }
        
        return {
            **self.execution_stats,
            "success_rate": success_rate,
            "statistics_by_type": stats_by_type
        }
    
    def listar_questoes_geradas(self) -> list:
        """
        Lista todas as questões geradas salvas.
        
        Returns:
            Lista de arquivos de questões
        """
        questoes = []
        for arquivo in self.output_dir.glob("questao_*.json"):
            try:
                with open(arquivo, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    questoes.append({
                        "arquivo": arquivo.name,
                        "id_questao": data.get("id_questao"),
                        "disciplina": data.get("disciplina"),
                        "data_geracao": data.get("data_geracao"),
                        "score_qualidade": data.get("score_qualidade", 0)
                    })
            except Exception as e:
                self.logger.warning(f"Erro ao ler arquivo {arquivo}: {e}")
                continue
        
        # Ordenar por data de geração (mais recente primeiro)
        questoes.sort(key=lambda x: x.get("data_geracao", ""), reverse=True)
        
        return questoes
    
    def carregar_questao(self, arquivo: str) -> Optional[QuestaoJuridica]:
        """
        Carrega uma questão específica.
        
        Args:
            arquivo: Nome do arquivo
            
        Returns:
            Questão carregada ou None
        """
        arquivo_path = self.output_dir / arquivo
        
        if not arquivo_path.exists():
            self.logger.warning(f"Arquivo não encontrado: {arquivo}")
            return None
        
        try:
            with open(arquivo_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return QuestaoJuridica.model_validate(data)
        except Exception as e:
            self.logger.error(f"Erro ao carregar questão: {e}")
            return None
    
    def _criar_estado_inicial(self, input_data: FlowInput) -> FlowState:
        """
        Cria o estado inicial do fluxo.
        
        Args:
            input_data: Dados de entrada
            
        Returns:
            Estado inicial configurado
        """
        metadata = FlowMetadata(
            environment=input_data.environment
        )
        
        state = FlowState(
            metadata=metadata,
            disciplina=input_data.disciplina,
            id_materia=input_data.id_materia or "",
            tipo_questao=input_data.tipo_questao,
            tipo_peca=input_data.tipo_peca,
            custom_instructions=input_data.custom_instructions
        )
        
        return state
    
    def _processar_resultado_final(self, flow_state: FlowState, result) -> FlowOutput:
        """
        Processa o resultado final do fluxo.
        
        Args:
            flow_state: Estado final do fluxo
            result: Resultado bruto do fluxo
            
        Returns:
            Output estruturado
        """
        # Construir questão final a partir do resultado do flow
        questao_final = None
        
        # Verificar se temos result válido (que pode vir da FormatterCrew)
        if result:
            try:
                # Se o result tem model_dump, usar diretamente
                if hasattr(result, 'model_dump'):
                    questao_data = result.model_dump()
                    questao_final = QuestaoJuridica.model_validate(questao_data)
                # Se o result é um dict, tentar validar diretamente
                elif isinstance(result, dict):
                    questao_final = QuestaoJuridica.model_validate(result)
                # Se o result é uma string, tentar extrair JSON
                elif isinstance(result, str):
                    import json
                    try:
                        questao_data = json.loads(result)
                        questao_final = QuestaoJuridica.model_validate(questao_data)
                    except json.JSONDecodeError:
                        self.logger.warning("Não foi possível extrair JSON do resultado")
                        
            except Exception as e:
                self.logger.error(f"Erro ao processar resultado final: {e}")
        
        # Determinar status baseado em questao_final e flow_state
        has_errors = getattr(flow_state, 'has_errors', False)
        is_completed = getattr(flow_state, 'is_completed', True)
        
        if questao_final and is_completed and not has_errors:
            status = "success"
            mensagem = "Questão gerada com sucesso"
        elif questao_final and has_errors:
            status = "partial_success"
            mensagem = "Questão gerada com alguns avisos"
        else:
            status = "error"
            mensagem = "Falha na geração da questão"
        
        return FlowOutput(
            questao=questao_final,
            flow_metadata=getattr(flow_state, 'metadata', None) or FlowMetadata(),
            estado_final=flow_state,
            status=status,
            mensagem=mensagem
        )
    
    def _construir_questao_final(self, flow_state: FlowState) -> QuestaoJuridica:
        """
        Constrói a questão jurídica final a partir dos outputs das crews.
        
        Args:
            flow_state: Estado do fluxo com todos os outputs
            
        Returns:
            Questão jurídica completa
        """
        # Esta implementação agora é simplificada pois usamos o resultado direto da FormatterCrew
        # Este método só é chamado em casos especiais de fallback
        
        # Criar uma questão básica como fallback
        from datetime import datetime
        import uuid
        
        questao = QuestaoJuridica(
            id_questao=str(uuid.uuid4())[:8],
            id_materia=flow_state.id_materia or "GERAL",
            disciplina=flow_state.disciplina or "Direito Civil",
            texto_apoio="Texto de apoio gerado automaticamente",
            tipo_texto_apoio="Contextualização",
            perguntas=["Pergunta exemplo gerada automaticamente"],
            perguntas_com_respostas=[{
                "pergunta": "Pergunta exemplo", 
                "padrao_resposta": "Resposta exemplo"
            }],
            padrao_resposta_geral="Padrão de resposta geral exemplo",
            topicos_avaliacao=[{
                "topico_principal": "Tópico exemplo",
                "subtopicos": ["Subtópico exemplo"],
                "relevancia": "Baixa"
            }],
            referencias_legais=[{
                "tipo": "Lei",
                "numero": "10406",
                "ano": "2002",
                "artigo": "Art. 1º",
                "descricao": "Código Civil"
            }],
            fontes_consultadas=["Fontes exemplo"],
            quesitos_fixos={},
            quesitos_especificos=[],
            nivel_complexidade="Básico",
            score_qualidade=0.5,
            cobertura_topicos=0.5,
            tempo_geracao=getattr(flow_state.metadata, 'total_duration', 0),
            tokens_utilizados=getattr(flow_state.metadata, 'total_tokens_used', 0),
            validacao_estrutural=False,
            data_geracao=datetime.now().isoformat(),
            versao_sistema="1.0.0"
        )
        
        return questao
    
    def _salvar_questao(self, questao: QuestaoJuridica) -> str:
        """
        Salva a questão gerada em arquivo.
        
        Args:
            questao: Questão a ser salva
            
        Returns:
            Caminho do arquivo salvo
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"questao_{questao.disciplina.replace(' ', '_')}_{timestamp}.json"
        filepath = self.output_dir / filename
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(questao.model_dump(), f, indent=2, ensure_ascii=False, default=str)
            
            self.logger.info(f"Questão salva em: {filepath}")
            return str(filepath)
            
        except Exception as e:
            self.logger.error(f"Erro ao salvar questão: {e}")
            return ""
    
    def _atualizar_estatisticas(self, duracao: Optional[float]):
        """
        Atualiza estatísticas de execução.
        
        Args:
            duracao: Duração da execução em segundos
        """
        if duracao is not None:
            # Incrementar total antes de calcular média
            self.execution_stats["total_executions"] += 1
            total = self.execution_stats["total_executions"]
            current_avg = self.execution_stats["average_duration"]
            
            # Calcular nova média só se total > 0
            if total > 0:
                new_avg = ((current_avg * (total - 1)) + duracao) / total
                self.execution_stats["average_duration"] = new_avg 