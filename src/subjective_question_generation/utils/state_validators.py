"""
Módulo para validação de estados do fluxo.

Este módulo centraliza validações de integridade de estado,
garantindo que o fluxo de execução mantenha consistência
entre as diferentes etapas.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from src.subjective_question_generation.models.schemas import FlowState, FlowInput
from src.subjective_question_generation.models.schemas import TipoQuestao, TipoPeca
from src.subjective_question_generation.models.schemas import QuestaoJuridica
from src.subjective_question_generation.utils.constants import MATERIAS_OPCOES
from src.subjective_question_generation.models.schemas import QuestionCrewOutput

class FlowStateValidator:
    """
    Validador para estados do fluxo de execução.
    
    Garante integridade e consistência dos estados durante
    toda a execução do pipeline de geração de questões.
    """
    
    @staticmethod
    def validate_flow_input(flow_input: FlowInput) -> None:
        """
        Valida a entrada do fluxo.
        
        Args:
            flow_input: Dados de entrada do fluxo
            
        Raises:
            ValueError: Se alguma validação falhar
        """
        # Validar disciplina
        if not flow_input.disciplina:
            raise ValueError("Disciplina é obrigatória")
        
        if flow_input.disciplina not in MATERIAS_OPCOES:
            raise ValueError(f"Disciplina '{flow_input.disciplina}' não encontrada. "
                           f"Opções disponíveis: {', '.join(MATERIAS_OPCOES)}")
        
        # Validar tipo de questão
        if not isinstance(flow_input.tipo_questao, TipoQuestao):
            raise ValueError("tipo_questao deve ser uma instância de TipoQuestao")
        
        # Validar consistência entre tipo de questão e tipo de peça
        if flow_input.tipo_questao == TipoQuestao.PECA:
            if not flow_input.tipo_peca:
                raise ValueError("tipo_peca é obrigatório quando tipo_questao é PECA")
            if not isinstance(flow_input.tipo_peca, TipoPeca):
                raise ValueError("tipo_peca deve ser uma instância de TipoPeca")
        else:
            if flow_input.tipo_peca:
                raise ValueError("tipo_peca só deve ser fornecido quando tipo_questao é PECA")
        
        # Validar número de perguntas
        if flow_input.numero_perguntas < 1 or flow_input.numero_perguntas > 10:
            raise ValueError("numero_perguntas deve estar entre 1 e 10")
    
    @staticmethod
    def validate_flow_state(flow_state: FlowState) -> None:
        """
        Valida o estado do fluxo.
        
        Args:
            flow_state: Estado do fluxo
            
        Raises:
            ValueError: Se alguma validação falhar
        """
        # Validar IDs obrigatórios
        if not flow_state.state_id:
            raise ValueError("state_id é obrigatório")
        
        if not flow_state.disciplina:
            raise ValueError("disciplina é obrigatória no estado")
        
        # Validar metadata
        if not flow_state.prompts:
            raise ValueError("metadata é obrigatória")
        
        FlowStateValidator.validate_flow_metadata(flow_state.prompts)
        
        # Validar execução
        if flow_state.current_step:
            FlowStateValidator.validate_execution_steps(flow_state.current_step)
        
        # Validar consistência de status
        if flow_state.is_completed and flow_state.error_message:
            # Pode ser um success parcial, mas vamos registrar o aviso
            pass  # Permitido - pode ser partial_success
        
        # Validar outputs se presentes
        if flow_state.perguntas:
            FlowStateValidator.validate_question_output(flow_state.perguntas)
    
    @staticmethod
    def validate_flow_metadata(metadata: FlowState) -> None:
        """
        Valida metadados do fluxo.
        
        Args:
            metadata: Metadados do fluxo
            
        Raises:
            ValueError: Se alguma validação falhar
        """
        if not metadata.execution_id:
            raise ValueError("flow_id é obrigatório nos metadados")
        
        if not metadata.tempo_inicio:
            raise ValueError("execution_start é obrigatório nos metadados")
        
        # Validar duração se execution_end existir
        if metadata.tempo_fim:
            if metadata.tempo_fim < metadata.tempo_inicio:
                raise ValueError("execution_end não pode ser anterior a execution_start")
            
            if metadata.total_duration is not None:
                calculated_duration = (metadata.tempo_fim - metadata.tempo_inicio).total_seconds()
                if abs(calculated_duration - metadata.total_duration) > 1.0:  # Tolerância de 1 segundo
                    raise ValueError("tempo_total inconsistente com timestamps")
        
        # Validar métricas
        if metadata.success_rate < 0 or metadata.success_rate > 1:
            raise ValueError("success_rate deve estar entre 0 e 1")
        
        if metadata.total_tokens_used < 0:
            raise ValueError("total_tokens_used não pode ser negativo")
        
        if metadata.estimated_cost is not None and metadata.estimated_cost < 0:
            raise ValueError("estimated_cost não pode ser negativo")
    
    @staticmethod
    def validate_execution_steps(steps: List[FlowState]) -> None:
        """
        Valida as etapas de execução.
        
        Args:
            steps: Lista de etapas de execução
            
        Raises:
            ValueError: Se alguma validação falhar
        """
        if not steps:
            return  # Lista vazia é válida
        
        for i, step in enumerate(steps):
            # Validar step_id
            if not step.current_step:
                raise ValueError(f"step_id é obrigatório na etapa {i}")
            
            # Validar crew_type
            if not step.tipo_questao:
                raise ValueError(f"crew_type é obrigatório na etapa {i}")
            
            # Validar timing se step estiver completed
            if step.is_completed:
                if not step.tempo_fim:
                    raise ValueError(f"tempo_fim é obrigatório para etapa completada {i}")
                
                if step.tempo_inicio and step.tempo_fim < step.tempo_inicio:
                    raise ValueError(f"tempo_fim anterior a tempo_inicio na etapa {i}")
            
            # Validar retry count
            if step.has_errors:
                raise ValueError(f"has_errors não pode ser True na etapa {i}")
    
    @staticmethod
    def validate_question_output(question_output: QuestionCrewOutput) -> None:
        """
        Valida o output da question crew.
        
        Args:
            question_output: Output da question crew
            
        Raises:
            ValueError: Se alguma validação falhar
        """
        # Implementar validações específicas do question output
        # Pode variar dependendo da estrutura exata do output
        if not question_output.perguntas:
            raise ValueError("question_output deve conter pelo menos uma pergunta")
    
    @staticmethod
    def validate_generated_questao(questao: QuestaoJuridica, expected_type: TipoQuestao) -> None:
        """
        Valida uma questão gerada contra as especificações do tipo.
        
        Args:
            questao: Questão gerada
            expected_type: Tipo esperado da questão
            
        Raises:
            ValueError: Se alguma validação falhar
        """
        # Validações gerais
        if not questao.texto_apoio or len(questao.texto_apoio) < 50:
            raise ValueError("texto_apoio muito curto ou ausente")
        
        if not questao.perguntas:
            raise ValueError("questão deve conter pelo menos uma pergunta")
        
        if not questao.disciplina:
            raise ValueError("disciplina é obrigatória na questão")
        
        # Validações específicas por tipo
        if expected_type == TipoQuestao.PARECER:
            FlowStateValidator._validate_parecer_questao(questao)
        elif expected_type == TipoQuestao.PECA:
            FlowStateValidator._validate_peca_questao(questao)
        elif expected_type == TipoQuestao.PADRAO:
            FlowStateValidator._validate_padrao_questao(questao)
        
        # Validar quesitos
        if not questao.quesitos_fixos:
            raise ValueError("quesitos_fixos são obrigatórios")
        
        # Validar data de geração
        if not questao.data_geracao:
            raise ValueError("data_geracao é obrigatória")
    
    @staticmethod
    def _validate_parecer_questao(questao: QuestaoJuridica) -> None:
        """Valida questão tipo PARECER."""
        if len(questao.perguntas) != 3:
            raise ValueError(f"PARECER deve ter exatamente 3 perguntas, encontradas {len(questao.perguntas)}")
        
        # Verificar se texto de apoio tem características de parecer (narrativa)
        if len(questao.texto_apoio) < 100:
            raise ValueError("PARECER deve ter texto de apoio mais extenso (min 100 caracteres)")
    
    @staticmethod
    def _validate_peca_questao(questao: QuestaoJuridica) -> None:
        """Valida questão tipo PEÇA."""
        if len(questao.perguntas) != 1:
            raise ValueError(f"PEÇA deve ter exatamente 1 comando, encontrados {len(questao.perguntas)}")
        
        # Verificar se o comando tem características de peça processual
        comando = questao.perguntas[0].lower()
        palavras_chave = ['contestação', 'apelação', 'recurso', 'petição', 'defesa', 'impugnação']
        if not any(palavra in comando for palavra in palavras_chave):
            raise ValueError("PEÇA deve conter comando processual reconhecível")
    
    @staticmethod
    def _validate_padrao_questao(questao: QuestaoJuridica) -> None:
        """Valida questão tipo PADRÃO."""
        if len(questao.perguntas) < 1 or len(questao.perguntas) > 5:
            raise ValueError(f"PADRÃO deve ter entre 1 e 5 perguntas, encontradas {len(questao.perguntas)}")

class StateTransitionValidator:
    """
    Validador para transições de estado do fluxo.
    
    Garante que as transições entre estados sejam válidas
    e mantenham a integridade do fluxo.
    """
    
    @staticmethod
    def validate_transition(from_state: Optional[FlowState], to_state: FlowState) -> None:
        """
        Valida transição entre estados.
        
        Args:
            from_state: Estado anterior (pode ser None para estado inicial)
            to_state: Novo estado
            
        Raises:
            ValueError: Se a transição for inválida
        """
        # Validar estado de destino
        FlowStateValidator.validate_flow_state(to_state)
        
        if from_state is None:
            # Transição para estado inicial - apenas validar que está correto
            return
        
        # Validar que IDs permanecem consistentes
        if from_state.state_id != to_state.state_id:
            raise ValueError("state_id não pode mudar durante transições")
        
        if from_state.disciplina != to_state.disciplina:
            raise ValueError("disciplina não pode mudar durante transições")
        
        # Validar progressão temporal
        if (from_state.metadata.execution_start and to_state.metadata.execution_start and
            to_state.metadata.execution_start < from_state.metadata.execution_start):
            raise ValueError("execution_start não pode retroceder")
        
        # Validar que execution_steps só crescem
        if len(to_state.execution_steps) < len(from_state.execution_steps):
            raise ValueError("execution_steps não podem diminuir")
        
        # Validar que não há regressão em is_completed
        if from_state.is_completed and not to_state.is_completed:
            raise ValueError("não é possível reverter status de completed")

# Funções utilitárias para uso direto
def validate_input(flow_input: FlowInput) -> None:
    """Valida entrada do fluxo."""
    FlowStateValidator.validate_flow_input(flow_input)

def validate_state(flow_state: FlowState) -> None:
    """Valida estado do fluxo."""
    FlowStateValidator.validate_flow_state(flow_state)

def validate_questao(questao: QuestaoJuridica, expected_type: TipoQuestao) -> None:
    """Valida questão gerada."""
    FlowStateValidator.validate_generated_questao(questao, expected_type) 