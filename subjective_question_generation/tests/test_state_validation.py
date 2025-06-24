"""
Testes para validação de estados do fluxo.

Este módulo testa todas as validações de integridade de estado,
garantindo que o fluxo mantenha consistência durante a execução.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock

from src.subjective_question_generation.models.base import TipoQuestao, TipoPeca
from src.subjective_question_generation.models.flow_models import (
    FlowInput, FlowState, FlowMetadata, ExecutionStep, ExecutionStatus, CrewType
)
from src.subjective_question_generation.models.final_output import QuestaoJuridica
from src.subjective_question_generation.utils.state_validators import (
    FlowStateValidator, StateTransitionValidator, validate_input, validate_state, validate_questao
)

class TestFlowInputValidation:
    """Testa validação de entrada do fluxo."""
    
    def test_valid_flow_input_padrao(self, flow_input_padrao):
        """Testa validação de FlowInput válido tipo PADRÃO."""
        # Não deve levantar exceção
        validate_input(flow_input_padrao)
        FlowStateValidator.validate_flow_input(flow_input_padrao)
    
    def test_valid_flow_input_parecer(self, flow_input_parecer):
        """Testa validação de FlowInput válido tipo PARECER."""
        validate_input(flow_input_parecer)
    
    def test_valid_flow_input_peca(self, flow_input_peca):
        """Testa validação de FlowInput válido tipo PEÇA."""
        validate_input(flow_input_peca)
    
    def test_invalid_flow_input_empty_disciplina(self):
        """Testa que disciplina vazia falha na validação."""
        invalid_input = FlowInput(
            disciplina="",
            tipo_questao=TipoQuestao.PADRAO
        )
        
        with pytest.raises(ValueError, match="Disciplina é obrigatória"):
            validate_input(invalid_input)
    
    def test_invalid_flow_input_unknown_disciplina(self):
        """Testa que disciplina desconhecida falha na validação."""
        invalid_input = FlowInput(
            disciplina="Direito Inexistente",
            tipo_questao=TipoQuestao.PADRAO
        )
        
        with pytest.raises(ValueError, match="não encontrada"):
            validate_input(invalid_input)
    
    def test_invalid_flow_input_peca_without_tipo_peca(self):
        """Testa que PEÇA sem tipo_peca falha na validação."""
        invalid_input = FlowInput(
            disciplina="Direito Civil",
            tipo_questao=TipoQuestao.PECA
            # tipo_peca ausente
        )
        
        with pytest.raises(ValueError, match="tipo_peca é obrigatório"):
            validate_input(invalid_input)
    
    def test_invalid_flow_input_padrao_with_tipo_peca(self):
        """Testa que PADRÃO com tipo_peca falha na validação."""
        invalid_input = FlowInput(
            disciplina="Direito Civil",
            tipo_questao=TipoQuestao.PADRAO,
            tipo_peca=TipoPeca.CONTESTACAO  # Não deveria estar presente
        )
        
        with pytest.raises(ValueError, match="só deve ser fornecido quando"):
            validate_input(invalid_input)
    
    def test_invalid_flow_input_bad_numero_perguntas(self):
        """Testa que número de perguntas inválido falha na validação."""
        invalid_input_zero = FlowInput(
            disciplina="Direito Civil",
            tipo_questao=TipoQuestao.PADRAO,
            numero_perguntas=0
        )
        
        invalid_input_alto = FlowInput(
            disciplina="Direito Civil",
            tipo_questao=TipoQuestao.PADRAO,
            numero_perguntas=15
        )
        
        with pytest.raises(ValueError, match="deve estar entre 1 e 10"):
            validate_input(invalid_input_zero)
        
        with pytest.raises(ValueError, match="deve estar entre 1 e 10"):
            validate_input(invalid_input_alto)
    
    def test_invalid_flow_input_bad_nivel_complexidade(self):
        """Testa que nível de complexidade inválido falha na validação."""
        invalid_input = FlowInput(
            disciplina="Direito Civil",
            tipo_questao=TipoQuestao.PADRAO,
            nivel_complexidade="ultraavançado"  # Não é válido
        )
        
        with pytest.raises(ValueError, match="deve ser um de"):
            validate_input(invalid_input)

class TestFlowMetadataValidation:
    """Testa validação de metadados do fluxo."""
    
    def test_valid_flow_metadata(self, flow_metadata_sample):
        """Testa validação de metadados válidos."""
        FlowStateValidator.validate_flow_metadata(flow_metadata_sample)
    
    def test_invalid_metadata_no_flow_id(self):
        """Testa que metadata sem flow_id falha."""
        invalid_metadata = FlowMetadata(
            flow_id="",  # Vazio
            execution_start=datetime.now()
        )
        
        with pytest.raises(ValueError, match="flow_id é obrigatório"):
            FlowStateValidator.validate_flow_metadata(invalid_metadata)
    
    def test_invalid_metadata_no_execution_start(self):
        """Testa que metadata sem execution_start falha."""
        invalid_metadata = FlowMetadata(
            flow_id="test-12345"
            # execution_start ausente será None por default do Pydantic
        )
        invalid_metadata.execution_start = None
        
        with pytest.raises(ValueError, match="execution_start é obrigatório"):
            FlowStateValidator.validate_flow_metadata(invalid_metadata)
    
    def test_invalid_metadata_bad_timing(self):
        """Testa que timing inconsistente falha."""
        now = datetime.now()
        invalid_metadata = FlowMetadata(
            flow_id="test-12345",
            execution_start=now,
            execution_end=now - timedelta(seconds=30),  # End antes de start
            total_duration=30.0
        )
        
        with pytest.raises(ValueError, match="não pode ser anterior"):
            FlowStateValidator.validate_flow_metadata(invalid_metadata)
    
    def test_invalid_metadata_inconsistent_duration(self):
        """Testa que duração inconsistente falha."""
        now = datetime.now()
        invalid_metadata = FlowMetadata(
            flow_id="test-12345",
            execution_start=now,
            execution_end=now + timedelta(seconds=30),
            total_duration=60.0  # Duração inconsistente (deveria ser ~30)
        )
        
        with pytest.raises(ValueError, match="total_duration inconsistente"):
            FlowStateValidator.validate_flow_metadata(invalid_metadata)
    
    def test_invalid_metadata_negative_values(self):
        """Testa que valores negativos falham."""
        # Success rate negativo
        invalid_metadata1 = FlowMetadata(
            flow_id="test-12345",
            execution_start=datetime.now(),
            success_rate=-0.1
        )
        
        with pytest.raises(ValueError, match="success_rate deve estar entre 0 e 1"):
            FlowStateValidator.validate_flow_metadata(invalid_metadata1)
        
        # Success rate maior que 1
        invalid_metadata2 = FlowMetadata(
            flow_id="test-12345",
            execution_start=datetime.now(),
            success_rate=1.5
        )
        
        with pytest.raises(ValueError, match="success_rate deve estar entre 0 e 1"):
            FlowStateValidator.validate_flow_metadata(invalid_metadata2)
        
        # Tokens negativos
        invalid_metadata3 = FlowMetadata(
            flow_id="test-12345",
            execution_start=datetime.now(),
            total_tokens_used=-100
        )
        
        with pytest.raises(ValueError, match="total_tokens_used não pode ser negativo"):
            FlowStateValidator.validate_flow_metadata(invalid_metadata3)

class TestExecutionStepsValidation:
    """Testa validação de etapas de execução."""
    
    def test_valid_execution_steps(self, execution_step_sample):
        """Testa validação de etapas válidas."""
        steps = [execution_step_sample]
        FlowStateValidator.validate_execution_steps(steps)
    
    def test_empty_execution_steps(self):
        """Testa que lista vazia de etapas é válida."""
        FlowStateValidator.validate_execution_steps([])
    
    def test_invalid_step_no_step_id(self):
        """Testa que etapa sem step_id falha."""
        invalid_step = ExecutionStep(
            step_id="",  # Vazio
            crew_type=CrewType.QUESTION,
            status=ExecutionStatus.PENDING
        )
        
        with pytest.raises(ValueError, match="step_id é obrigatório"):
            FlowStateValidator.validate_execution_steps([invalid_step])
    
    def test_invalid_step_no_crew_type(self):
        """Testa que etapa sem crew_type falha."""
        # Como crew_type é obrigatório no modelo Pydantic, testamos a criação
        with pytest.raises(ValueError):
            ExecutionStep(
                step_id="step-123",
                status=ExecutionStatus.PENDING
                # crew_type ausente - deve falhar na criação
            )
    
    def test_invalid_step_completed_without_end_time(self):
        """Testa que etapa completed sem end_time falha."""
        invalid_step = ExecutionStep(
            step_id="step-123",
            crew_type=CrewType.QUESTION,
            status=ExecutionStatus.COMPLETED
            # end_time ausente
        )
        
        with pytest.raises(ValueError, match="end_time é obrigatório para etapa completada"):
            FlowStateValidator.validate_execution_steps([invalid_step])
    
    def test_invalid_step_bad_timing(self):
        """Testa que timing inconsistente falha."""
        now = datetime.now()
        invalid_step = ExecutionStep(
            step_id="step-123",
            crew_type=CrewType.QUESTION,
            status=ExecutionStatus.COMPLETED,
            start_time=now,
            end_time=now - timedelta(seconds=10)  # End antes de start
        )
        
        with pytest.raises(ValueError, match="end_time anterior a start_time"):
            FlowStateValidator.validate_execution_steps([invalid_step])
    
    def test_invalid_step_negative_retry_count(self):
        """Testa que retry count negativo falha."""
        invalid_step = ExecutionStep(
            step_id="step-123",
            crew_type=CrewType.QUESTION,
            status=ExecutionStatus.PENDING,
            retry_count=-1
        )
        
        with pytest.raises(ValueError, match="retry_count não pode ser negativo"):
            FlowStateValidator.validate_execution_steps([invalid_step])
    
    def test_invalid_step_negative_tokens(self):
        """Testa que tokens negativos falham."""
        invalid_step = ExecutionStep(
            step_id="step-123",
            crew_type=CrewType.QUESTION,
            status=ExecutionStatus.PENDING,
            tokens_used=-50
        )
        
        with pytest.raises(ValueError, match="tokens_used não pode ser negativo"):
            FlowStateValidator.validate_execution_steps([invalid_step])

class TestFlowStateValidation:
    """Testa validação do estado do fluxo."""
    
    def test_valid_flow_state_initial(self, flow_state_initial):
        """Testa validação de estado inicial válido."""
        validate_state(flow_state_initial)
    
    def test_valid_flow_state_completed(self, flow_state_completed):
        """Testa validação de estado completo válido."""
        validate_state(flow_state_completed)
    
    def test_invalid_state_no_state_id(self, flow_state_initial):
        """Testa que estado sem state_id falha."""
        flow_state_initial.state_id = ""
        
        with pytest.raises(ValueError, match="state_id é obrigatório"):
            validate_state(flow_state_initial)
    
    def test_invalid_state_no_disciplina(self, flow_state_initial):
        """Testa que estado sem disciplina falha."""
        flow_state_initial.disciplina = ""
        
        with pytest.raises(ValueError, match="disciplina é obrigatória no estado"):
            validate_state(flow_state_initial)
    
    def test_invalid_state_no_metadata(self, flow_state_initial):
        """Testa que estado sem metadata falha."""
        flow_state_initial.metadata = None
        
        with pytest.raises(ValueError, match="metadata é obrigatória"):
            validate_state(flow_state_initial)

class TestQuestaoValidation:
    """Testa validação de questões geradas."""
    
    def test_valid_questao_padrao(self, questao_juridica_padrao):
        """Testa validação de questão PADRÃO válida."""
        validate_questao(questao_juridica_padrao, TipoQuestao.PADRAO)
    
    def test_valid_questao_parecer(self, questao_juridica_parecer):
        """Testa validação de questão PARECER válida."""
        validate_questao(questao_juridica_parecer, TipoQuestao.PARECER)
    
    def test_valid_questao_peca(self, questao_juridica_peca):
        """Testa validação de questão PEÇA válida."""
        validate_questao(questao_juridica_peca, TipoQuestao.PECA)
    
    def test_invalid_questao_no_texto_apoio(self, questao_juridica_padrao):
        """Testa que questão sem texto de apoio falha."""
        questao_juridica_padrao.texto_apoio = ""
        
        with pytest.raises(ValueError, match="texto_apoio muito curto ou ausente"):
            validate_questao(questao_juridica_padrao, TipoQuestao.PADRAO)
    
    def test_invalid_questao_short_texto_apoio(self, questao_juridica_padrao):
        """Testa que texto de apoio muito curto falha."""
        questao_juridica_padrao.texto_apoio = "Muito curto"  # Menos de 50 caracteres
        
        with pytest.raises(ValueError, match="texto_apoio muito curto ou ausente"):
            validate_questao(questao_juridica_padrao, TipoQuestao.PADRAO)
    
    def test_invalid_questao_no_perguntas(self, questao_juridica_padrao):
        """Testa que questão sem perguntas falha."""
        questao_juridica_padrao.perguntas = []
        
        with pytest.raises(ValueError, match="questão deve conter pelo menos uma pergunta"):
            validate_questao(questao_juridica_padrao, TipoQuestao.PADRAO)
    
    def test_invalid_questao_no_disciplina(self, questao_juridica_padrao):
        """Testa que questão sem disciplina falha."""
        questao_juridica_padrao.disciplina = ""
        
        with pytest.raises(ValueError, match="disciplina é obrigatória na questão"):
            validate_questao(questao_juridica_padrao, TipoQuestao.PADRAO)
    
    def test_invalid_questao_no_quesitos(self, questao_juridica_padrao):
        """Testa que questão sem quesitos falha."""
        questao_juridica_padrao.quesitos_fixos = None
        
        with pytest.raises(ValueError, match="quesitos_fixos são obrigatórios"):
            validate_questao(questao_juridica_padrao, TipoQuestao.PADRAO)
    
    def test_invalid_parecer_wrong_number_questions(self, questao_juridica_parecer):
        """Testa que PARECER com número errado de perguntas falha."""
        questao_juridica_parecer.perguntas = questao_juridica_parecer.perguntas[:2]  # Só 2 em vez de 3
        
        with pytest.raises(ValueError, match="PARECER deve ter exatamente 3 perguntas"):
            validate_questao(questao_juridica_parecer, TipoQuestao.PARECER)
    
    def test_invalid_parecer_short_texto(self, questao_juridica_parecer):
        """Testa que PARECER com texto muito curto falha."""
        questao_juridica_parecer.texto_apoio = "Texto muito curto para parecer"  # Menos de 100 caracteres
        
        with pytest.raises(ValueError, match="texto_apoio muito curto ou ausente"):
            validate_questao(questao_juridica_parecer, TipoQuestao.PARECER)
    
    def test_invalid_peca_wrong_number_commands(self, questao_juridica_peca):
        """Testa que PEÇA com número errado de comandos falha."""
        # Adicionar mais perguntas (deveria ter só 1)
        questao_juridica_peca.perguntas.append(questao_juridica_peca.perguntas[0])
        
        with pytest.raises(ValueError, match="PEÇA deve ter exatamente 1 comando"):
            validate_questao(questao_juridica_peca, TipoQuestao.PECA)
    
    def test_invalid_peca_no_processual_keywords(self, questao_juridica_peca):
        """Testa que PEÇA sem palavras-chave processuais falha."""
        # Remover palavras-chave processuais da pergunta (perguntas é lista de strings)
        questao_juridica_peca.perguntas[0] = "Analise a situação jurídica."
        
        with pytest.raises(ValueError, match="PEÇA deve conter comando processual reconhecível"):
            validate_questao(questao_juridica_peca, TipoQuestao.PECA)
    
    def test_invalid_padrao_too_many_questions(self, questao_juridica_padrao):
        """Testa que PADRÃO com muitas perguntas falha."""
        # Adicionar muitas perguntas (mais de 5)
        for i in range(6):
            questao_juridica_padrao.perguntas.append(questao_juridica_padrao.perguntas[0])
        
        with pytest.raises(ValueError, match="PADRÃO deve ter entre 1 e 5 perguntas"):
            validate_questao(questao_juridica_padrao, TipoQuestao.PADRAO)

class TestStateTransitionValidation:
    """Testa validação de transições de estado."""
    
    def test_valid_initial_transition(self, flow_state_initial):
        """Testa transição válida para estado inicial."""
        StateTransitionValidator.validate_transition(None, flow_state_initial)
    
    def test_valid_state_progression(self, flow_state_initial, flow_state_completed):
        """Testa progressão válida de estado."""
        StateTransitionValidator.validate_transition(flow_state_initial, flow_state_completed)
    
    def test_invalid_transition_changed_state_id(self, flow_state_initial, flow_state_completed):
        """Testa que mudança de state_id falha."""
        flow_state_completed.state_id = "different-id"
        
        with pytest.raises(ValueError, match="state_id não pode mudar"):
            StateTransitionValidator.validate_transition(flow_state_initial, flow_state_completed)
    
    def test_invalid_transition_changed_disciplina(self, flow_state_initial, flow_state_completed):
        """Testa que mudança de disciplina falha."""
        flow_state_completed.disciplina = "Disciplina Diferente"
        
        with pytest.raises(ValueError, match="disciplina não pode mudar"):
            StateTransitionValidator.validate_transition(flow_state_initial, flow_state_completed)
    
    def test_invalid_transition_time_regression(self, flow_state_initial, flow_state_completed):
        """Testa que regressão temporal falha."""
        # Fazer o estado "final" ter timestamp anterior
        earlier_time = flow_state_initial.metadata.execution_start - timedelta(minutes=1)
        flow_state_completed.metadata.execution_start = earlier_time
        flow_state_completed.metadata.execution_end = earlier_time + timedelta(seconds=1)
        flow_state_completed.metadata.total_duration = 1.0
        
        with pytest.raises(ValueError, match="execution_start não pode retroceder"):
            StateTransitionValidator.validate_transition(flow_state_initial, flow_state_completed)
    
    def test_invalid_transition_steps_regression(self, flow_state_initial, flow_state_completed, execution_step_sample):
        """Testa que regressão de etapas falha."""
        # Estado "final" com menos etapas que o inicial
        step1 = execution_step_sample
        step2 = execution_step_sample.model_copy()
        step2.step_id = "step-2"
        
        flow_state_initial.execution_steps = [step1, step2]  # 2 etapas
        flow_state_completed.execution_steps = [step1]  # 1 etapa
        
        with pytest.raises(ValueError, match="execution_steps não podem diminuir"):
            StateTransitionValidator.validate_transition(flow_state_initial, flow_state_completed)
    
    def test_invalid_transition_completed_regression(self, flow_state_initial, flow_state_completed):
        """Testa que regressão de status completed falha."""
        # Estado inicial marked como completed, final como não completed
        flow_state_initial.is_completed = True
        flow_state_completed.is_completed = False
        
        with pytest.raises(ValueError, match="não é possível reverter status de completed"):
            StateTransitionValidator.validate_transition(flow_state_initial, flow_state_completed)

class TestIntegratedValidationScenarios:
    """Testa cenários integrados de validação."""
    
    def test_complete_flow_validation_padrao(self, flow_input_padrao, questao_juridica_padrao):
        """Testa validação completa de fluxo PADRÃO."""
        # Validar entrada
        validate_input(flow_input_padrao)
        
        # Validar questão final
        validate_questao(questao_juridica_padrao, flow_input_padrao.tipo_questao)
    
    def test_complete_flow_validation_parecer(self, flow_input_parecer, questao_juridica_parecer):
        """Testa validação completa de fluxo PARECER."""
        validate_input(flow_input_parecer)
        validate_questao(questao_juridica_parecer, flow_input_parecer.tipo_questao)
    
    def test_complete_flow_validation_peca(self, flow_input_peca, questao_juridica_peca):
        """Testa validação completa de fluxo PEÇA."""
        validate_input(flow_input_peca)
        validate_questao(questao_juridica_peca, flow_input_peca.tipo_questao)
    
    def test_validation_error_propagation(self):
        """Testa que erros de validação são propagados corretamente."""
        # Criar input inválido que deve falhar em múltiplos pontos
        invalid_input = FlowInput(
            disciplina="",  # Vazio
            tipo_questao=TipoQuestao.PECA,  # Mas sem tipo_peca
            numero_perguntas=0  # Inválido
        )
        
        # Deve falhar na primeira validação (disciplina vazia)
        with pytest.raises(ValueError, match="Disciplina é obrigatória"):
            validate_input(invalid_input)

if __name__ == "__main__":
    pytest.main([__file__, "-v"]) 