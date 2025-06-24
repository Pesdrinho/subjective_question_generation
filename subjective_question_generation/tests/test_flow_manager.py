"""
Testes para o FlowManager.

Este módulo testa o gerenciador de fluxo principal,
garantindo execução confiável e tratamento de erros.
"""

import pytest
import asyncio
import json
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock

from src.subjective_question_generation.models.base import TipoQuestao, TipoPeca
from src.subjective_question_generation.models.flow_models import FlowInput, FlowOutput
from src.subjective_question_generation.flow.flow_manager import FlowManager
from src.subjective_question_generation.constants import MATERIAS_OPCOES

class TestFlowManagerInitialization:
    """Testa inicialização do FlowManager."""
    
    def test_flow_manager_default_initialization(self):
        """Testa inicialização com parâmetros padrão."""
        manager = FlowManager()
        
        assert manager is not None
        assert manager.output_dir.exists()
        assert manager.logger is not None
        assert manager.execution_stats is not None
        assert manager.execution_stats["total_executions"] == 0
    
    def test_flow_manager_custom_initialization(self):
        """Testa inicialização com parâmetros customizados."""
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = FlowManager(
                output_dir=temp_dir,
                log_level="ERROR",
                save_intermediate=False
            )
            
            assert str(manager.output_dir) == temp_dir
            assert manager.logger is not None
    
    def test_flow_manager_statistics_initialization(self):
        """Testa inicialização das estatísticas."""
        manager = FlowManager()
        stats = manager.execution_stats
        
        # Verificar estrutura de estatísticas
        assert "total_executions" in stats
        assert "successful_executions" in stats
        assert "failed_executions" in stats
        assert "average_duration" in stats
        assert "executions_by_type" in stats
        
        # Verificar estatísticas por tipo
        for tipo in ["parecer", "peca", "padrao"]:
            assert tipo in stats["executions_by_type"]
            assert "total" in stats["executions_by_type"][tipo]
            assert "success" in stats["executions_by_type"][tipo]

class TestFlowManagerValidation:
    """Testa validações do FlowManager."""
    
    def test_input_validation_valid_inputs(self, flow_manager_mock, flow_inputs_all_types):
        """Testa validação com inputs válidos."""
        for tipo, flow_input in flow_inputs_all_types.items():
            # Não deve levantar exceção
            validated = flow_manager_mock._validar_entrada(flow_input)
            assert validated is not None
            assert validated.disciplina == flow_input.disciplina
            assert validated.tipo_questao == flow_input.tipo_questao
    
    def test_validar_entrada_disciplina_invalida(self, flow_manager_mock):
        """Testa validação com disciplina inválida."""
        invalid_input = FlowInput(disciplina="Disciplina Inexistente")
        
        with pytest.raises(ValueError, match="não é válida"):
            flow_manager_mock._validar_entrada(invalid_input)
    
    def test_validar_entrada_tipo_peca_obrigatorio(self, flow_manager_mock):
        """Testa validação quando PEÇA não tem tipo_peca."""
        invalid_input = FlowInput(
            disciplina="Direito Civil",
            tipo_questao=TipoQuestao.PECA,
            tipo_peca=None
        )
        
        with pytest.raises(ValueError, match="Tipo de peça é obrigatório"):
            flow_manager_mock._validar_entrada(invalid_input)
    
    def test_questao_validation_valid_questao(self, flow_manager_mock, questao_juridica_padrao):
        """Testa validação de questão válida."""
        # Não deve levantar exceção
        flow_manager_mock._validar_questao_gerada(questao_juridica_padrao, TipoQuestao.PADRAO)
    
    def test_questao_validation_invalid_questao(self, flow_manager_mock, questao_juridica_padrao):
        """Testa validação de questão inválida."""
        # Remover texto de apoio para tornar inválida
        questao_juridica_padrao.texto_apoio = ""
        
        with pytest.raises(ValueError):
            flow_manager_mock._validar_questao_gerada(questao_juridica_padrao, TipoQuestao.PADRAO)

class TestFlowManagerStateManagement:
    """Testa gerenciamento de estado do FlowManager."""
    
    def test_create_initial_state(self, flow_manager_mock, flow_input_padrao):
        """Testa criação de estado inicial."""
        state = flow_manager_mock._criar_estado_inicial(flow_input_padrao)
        
        assert state is not None
        assert state.state_id is not None
        assert state.disciplina == flow_input_padrao.disciplina
        assert state.tipo_questao == flow_input_padrao.tipo_questao
        assert state.is_completed == False
        assert state.has_errors == False
        assert state.metadata is not None
    
    def test_state_id_assignment(self, flow_manager_mock, flow_input_padrao):
        """Testa que cada estado recebe um ID único."""
        state1 = flow_manager_mock._criar_estado_inicial(flow_input_padrao)
        state2 = flow_manager_mock._criar_estado_inicial(flow_input_padrao)
        
        assert state1.state_id != state2.state_id
    
    def test_state_metadata_initialization(self, flow_manager_mock, flow_input_peca):
        """Testa inicialização correta dos metadados."""
        state = flow_manager_mock._criar_estado_inicial(flow_input_peca)
        
        assert state.metadata.flow_id is not None
        assert state.metadata.execution_start is not None
        assert state.metadata.environment == flow_input_peca.environment
        assert state.metadata.total_tokens_used == 0

class TestFlowManagerStatistics:
    """Testa sistema de estatísticas do FlowManager."""
    
    def test_statistics_initial_state(self, flow_manager_mock):
        """Testa estado inicial das estatísticas."""
        stats = flow_manager_mock.obter_estatisticas()
        
        assert stats["total_executions"] == 0
        assert stats["successful_executions"] == 0
        assert stats["failed_executions"] == 0
        assert stats["success_rate"] == 0.0
        assert stats["average_duration"] == 0.0
    
    def test_statistics_update_duration(self, flow_manager_mock):
        """Testa atualização de duração nas estatísticas."""
        # Simular algumas execuções
        flow_manager_mock._atualizar_estatisticas(30.5)
        flow_manager_mock._atualizar_estatisticas(45.2)
        flow_manager_mock._atualizar_estatisticas(22.8)
        
        stats = flow_manager_mock.execution_stats
        expected_avg = (30.5 + 45.2 + 22.8) / 3
        
        assert abs(stats["average_duration"] - expected_avg) < 0.01
    
    def test_statistics_by_type_tracking(self, flow_manager_mock):
        """Testa rastreamento de estatísticas por tipo."""
        # Simular execução PARECER
        flow_manager_mock.execution_stats["executions_by_type"]["parecer"]["total"] += 1
        flow_manager_mock.execution_stats["executions_by_type"]["parecer"]["success"] += 1
        
        # Simular execução PEÇA com falha
        flow_manager_mock.execution_stats["executions_by_type"]["peca"]["total"] += 1
        
        stats = flow_manager_mock.execution_stats["executions_by_type"]
        
        assert stats["parecer"]["total"] == 1
        assert stats["parecer"]["success"] == 1
        assert stats["peca"]["total"] == 1
        assert stats["peca"]["success"] == 0
    
    def test_statistics_success_rate_calculation(self, flow_manager_mock):
        """Testa cálculo da taxa de sucesso."""
        # Simular execuções
        flow_manager_mock.execution_stats["total_executions"] = 10
        flow_manager_mock.execution_stats["successful_executions"] = 7
        flow_manager_mock.execution_stats["failed_executions"] = 3
        
        stats = flow_manager_mock.obter_estatisticas()
        assert stats["success_rate"] == 0.7

class TestFlowManagerFileOperations:
    """Testa operações de arquivo do FlowManager."""
    
    def test_save_questao(self, flow_manager_mock, questao_juridica_padrao):
        """Testa salvamento de questão."""
        arquivo_salvo = flow_manager_mock._salvar_questao(questao_juridica_padrao)
        
        assert arquivo_salvo is not None
        assert Path(arquivo_salvo).exists()
        assert arquivo_salvo.endswith('.json')
        
        # Verificar conteúdo do arquivo
        with open(arquivo_salvo, 'r', encoding='utf-8') as f:
            conteudo = json.load(f)
            assert conteudo["disciplina"] == questao_juridica_padrao.disciplina
    
    def test_list_generated_questoes(self, flow_manager_mock, questao_juridica_padrao):
        """Testa listagem de questões geradas."""
        # Salvar uma questão
        flow_manager_mock._salvar_questao(questao_juridica_padrao)
        
        # Listar questões
        questoes = flow_manager_mock.listar_questoes_geradas()
        
        assert len(questoes) > 0
        assert any(q["disciplina"] == questao_juridica_padrao.disciplina for q in questoes)
    
    def test_load_questao(self, flow_manager_mock, questao_juridica_padrao):
        """Testa carregamento de questão salva."""
        # Salvar questão
        arquivo_salvo = flow_manager_mock._salvar_questao(questao_juridica_padrao)
        filename = Path(arquivo_salvo).name
        
        # Carregar questão
        questao_carregada = flow_manager_mock.carregar_questao(filename)
        
        assert questao_carregada is not None
        assert questao_carregada.disciplina == questao_juridica_padrao.disciplina
        assert questao_carregada.id_questao == questao_juridica_padrao.id_questao

class TestFlowManagerErrorHandling:
    """Testa tratamento de erros do FlowManager."""
    
    @pytest.mark.asyncio
    async def test_error_handling_invalid_input(self, flow_manager_mock):
        """Testa tratamento de erro com input inválido."""
        invalid_input = FlowInput(
            disciplina="Disciplina Inexistente",
            tipo_questao=TipoQuestao.PADRAO
        )
        
        result = await flow_manager_mock.executar_fluxo(invalid_input)
        
        assert result.status == "error"
        assert "não encontrada" in result.mensagem
        assert result.questao is None
    
    @pytest.mark.asyncio
    async def test_error_handling_flow_execution_exception(self, flow_manager_mock, flow_input_padrao):
        """Testa tratamento de exceção durante execução do fluxo."""
        with patch('subjective_question_generation.flow.questao_flow.QuestaoFlow') as mock_flow_class:
            # Configurar mock para levantar exceção
            mock_flow = Mock()
            mock_flow.kickoff_async = AsyncMock(side_effect=Exception("Erro simulado"))
            mock_flow_class.return_value = mock_flow
            
            result = await flow_manager_mock.executar_fluxo(flow_input_padrao)
            
            assert result.status == "error"
            assert "Erro na execução do fluxo" in result.mensagem
            assert result.questao is None
    
    def test_error_output_creation(self, flow_manager_mock):
        """Testa criação de output de erro."""
        mensagem_erro = "Erro de teste"
        error_output = flow_manager_mock._criar_output_erro(mensagem_erro)
        
        assert error_output.status == "error"
        assert error_output.mensagem == mensagem_erro
        assert error_output.questao is None
        assert error_output.flow_metadata is not None

@pytest.mark.asyncio
class TestFlowManagerExecution:
    """Testa execução do fluxo pelo FlowManager."""
    
    async def test_execute_flow_success_mock(self, flow_manager_mock, flow_input_padrao, questao_juridica_padrao):
        """Testa execução bem-sucedida com mock."""
        with patch('subjective_question_generation.flow.questao_flow.QuestaoFlow') as mock_flow_class:
            # Configurar mock para retornar sucesso
            mock_flow = Mock()
            mock_flow.kickoff_async = AsyncMock(return_value="Mock Success")
            mock_flow.state = Mock()
            mock_flow.state.metadata = Mock()
            mock_flow.state.metadata.execution_start = datetime.now()
            mock_flow.state.metadata.execution_end = None
            mock_flow.state.formatter_output = questao_juridica_padrao
            mock_flow.state.is_completed = True
            mock_flow.state.has_errors = False
            mock_flow_class.return_value = mock_flow
            
            # Mockar construção da questão final
            with patch.object(flow_manager_mock, '_construir_questao_final', return_value=questao_juridica_padrao):
                result = await flow_manager_mock.executar_fluxo(flow_input_padrao)
                
                assert result.status == "success"
                assert result.questao is not None
                assert result.questao.disciplina == flow_input_padrao.disciplina
    
    async def test_execute_flow_statistics_update(self, flow_manager_mock, flow_input_parecer):
        """Testa atualização de estatísticas durante execução."""
        initial_total = flow_manager_mock.execution_stats["total_executions"]
        initial_parecer = flow_manager_mock.execution_stats["executions_by_type"]["parecer"]["total"]
        
        # Mockar execução que falha
        with patch('subjective_question_generation.flow.questao_flow.QuestaoFlow') as mock_flow_class:
            mock_flow = Mock()
            mock_flow.kickoff_async = AsyncMock(side_effect=Exception("Erro simulado"))
            mock_flow_class.return_value = mock_flow
            
            await flow_manager_mock.executar_fluxo(flow_input_parecer)
            
            # Verificar atualização de estatísticas
            assert flow_manager_mock.execution_stats["total_executions"] == initial_total + 1
            assert flow_manager_mock.execution_stats["executions_by_type"]["parecer"]["total"] == initial_parecer + 1
            assert flow_manager_mock.execution_stats["failed_executions"] == 1
    
    async def test_execute_flow_simplified(self, flow_manager_mock):
        """Testa execução simplificada do fluxo."""
        with patch.object(flow_manager_mock, 'executar_fluxo') as mock_executar:
            mock_executar.return_value = AsyncMock()
            
            result = await flow_manager_mock.executar_fluxo_simplificado(
                disciplina="Direito Constitucional",
                tipo_questao=TipoQuestao.PARECER,
                nivel_complexidade="avançado",
                numero_perguntas=3
            )
            
            # Verificar que executar_fluxo foi chamado com FlowInput correto
            mock_executar.assert_called_once()
            call_args = mock_executar.call_args[0][0]  # Primeiro argumento
            assert call_args.disciplina == "Direito Constitucional"
            assert call_args.tipo_questao == TipoQuestao.PARECER
            assert call_args.nivel_complexidade == "avançado"
            assert call_args.numero_perguntas == 3

class TestFlowManagerIntegration:
    """Testes de integração do FlowManager."""
    
    def test_flow_manager_with_all_question_types(self, flow_inputs_all_types):
        """Testa que FlowManager pode processar todos os tipos de questão."""
        manager = FlowManager()
        
        for tipo, flow_input in flow_inputs_all_types.items():
            # Validar que o input é aceito
            validated = manager._validar_entrada(flow_input)
            assert validated.tipo_questao.value == tipo.lower()
            
            # Criar estado inicial
            state = manager._criar_estado_inicial(validated)
            assert state.tipo_questao.value == tipo.lower()
    
    def test_flow_manager_configuration_consistency(self):
        """Testa consistência de configuração do FlowManager."""
        manager = FlowManager()
        
        # Verificar que todas as disciplinas são aceitas
        for disciplina in MATERIAS_OPCOES:
            flow_input = FlowInput(
                disciplina=disciplina,
                tipo_questao=TipoQuestao.PADRAO
            )
            
            # Não deve levantar exceção
            validated = manager._validar_entrada(flow_input)
            assert validated.disciplina == disciplina
    
    def test_flow_manager_concurrent_execution_safety(self, flow_manager_mock):
        """Testa segurança de execução concorrente."""
        # Verificar que estatísticas são thread-safe (verificação básica)
        manager1 = FlowManager()
        manager2 = FlowManager()
        
        # Cada instância deve ter suas próprias estatísticas
        manager1.execution_stats["total_executions"] = 5
        assert manager2.execution_stats["total_executions"] == 0
    
    @pytest.mark.asyncio
    async def test_flow_manager_resource_cleanup(self, flow_manager_mock, flow_input_padrao):
        """Testa limpeza de recursos após execução."""
        # Executar com mock que falha
        with patch('subjective_question_generation.flow.questao_flow.QuestaoFlow') as mock_flow_class:
            mock_flow = Mock()
            mock_flow.kickoff_async = AsyncMock(side_effect=Exception("Erro simulado"))
            mock_flow_class.return_value = mock_flow
            
            result = await flow_manager_mock.executar_fluxo(flow_input_padrao)
            
            # Verificar que mesmo com erro, o resultado é retornado corretamente
            assert result is not None
            assert result.status == "error"
            assert result.flow_metadata is not None

class TestFlowManagerLLMErrorHandling:
    """Testa tratamento específico de erros de LLM."""
    
    def test_function_calling_llm_error_detection(self):
        """Testa detecção do erro específico 'function_calling_llm'."""
        from src.subjective_question_generation.run import is_llm_error
        
        # Casos que devem ser detectados como erro de LLM
        llm_errors = [
            "Failed to convert text into a Pydantic model due to error: 'NoneType' object has no attribute 'function_calling_llm'",
            "NoneType object has no attribute 'function_calling_llm'",
            "API key not found or invalid",
            "Rate limit exceeded for current quota",
            "Connection timeout to OpenAI API"
        ]
        
        for error in llm_errors:
            assert is_llm_error(error), f"Deveria detectar como erro LLM: {error}"
    
    def test_non_llm_error_detection(self):
        """Testa que erros não-LLM não são detectados como LLM."""
        from src.subjective_question_generation.run import is_llm_error
        
        # Casos que NÃO devem ser detectados como erro de LLM
        non_llm_errors = [
            "Erro de validação Pydantic",
            "FileNotFoundError: arquivo não encontrado",
            "ValueError: disciplina inválida",
            "ImportError: módulo não encontrado",
            "KeyError: chave não encontrada"
        ]
        
        for error in non_llm_errors:
            assert not is_llm_error(error), f"NÃO deveria detectar como erro LLM: {error}"
    
    @patch('src.subjective_question_generation.main.executar_fluxo_principal')
    async def test_llm_error_handling_in_flow_manager(self, mock_executar_fluxo):
        """Testa que erros de LLM são tratados corretamente no FlowManager."""
        from src.subjective_question_generation.run import executar_questao_simples
        
        # Simular erro de function_calling_llm
        mock_executar_fluxo.side_effect = Exception(
            "Failed to convert text into a Pydantic model due to error: 'NoneType' object has no attribute 'function_calling_llm'"
        )
        
        resultado = await executar_questao_simples("Direito Constitucional")
        
        # Verificar que o erro foi categorizado corretamente
        assert resultado["status"] == "error"
        assert not resultado["sucesso"]
        assert resultado["error_type"] == "llm_error"
        assert "function_calling_llm" in resultado["mensagem"]
    
    @patch('src.subjective_question_generation.main.executar_fluxo_principal')
    async def test_system_error_handling_in_flow_manager(self, mock_executar_fluxo):
        """Testa que erros de sistema são tratados corretamente."""
        from src.subjective_question_generation.run import executar_questao_simples
        
        # Simular erro de sistema (não LLM)
        mock_executar_fluxo.side_effect = ValueError("Disciplina inválida")
        
        resultado = await executar_questao_simples("Disciplina Inexistente")
        
        # Verificar que o erro foi categorizado corretamente
        assert resultado["status"] == "error"
        assert not resultado["sucesso"]
        assert resultado["error_type"] == "system_error"
        assert "Disciplina inválida" in resultado["mensagem"]
    
    def test_flow_manager_crew_initialization_validation(self, flow_manager_mock):
        """Testa validação da inicialização das crews para evitar erros de LLM."""
        # Este teste verifica se o FlowManager valida adequadamente a configuração das crews
        
        # Simular configuração inválida que pode levar a erros de function_calling_llm
        invalid_config = {
            "llm": None,  # LLM não configurado
            "verbose": True
        }
        
        with pytest.raises(ValueError, match="LLM deve estar configurado"):
            flow_manager_mock._validar_configuracao_crews(invalid_config)
    
    def test_flow_manager_llm_health_check(self, flow_manager_mock):
        """Testa verificação de saúde do LLM antes da execução."""
        # Verificar se o FlowManager pode detectar problemas de LLM antes da execução
        
        # Simular LLM indisponível
        with patch.dict('os.environ', {}, clear=True):  # Remove OPENAI_API_KEY
            health_check = flow_manager_mock._verificar_saude_llm()
            
            assert not health_check["healthy"]
            assert "API key" in health_check["message"]
    
    async def test_flow_execution_with_llm_timeout(self, flow_manager_mock, flow_input_padrao):
        """Testa comportamento quando LLM excede timeout."""
        
        # Simular timeout de LLM
        with patch('asyncio.wait_for') as mock_wait:
            mock_wait.side_effect = asyncio.TimeoutError("LLM timeout exceeded")
            
            with pytest.raises(asyncio.TimeoutError):
                await flow_manager_mock.executar_fluxo(flow_input_padrao)
    
    def test_flow_manager_error_recovery_strategies(self, flow_manager_mock):
        """Testa estratégias de recuperação de erro do FlowManager."""
        
        # Testar diferentes estratégias de retry para erros de LLM
        strategies = [
            {"error_type": "rate_limit", "retry_count": 3, "backoff": "exponential"},
            {"error_type": "timeout", "retry_count": 2, "backoff": "linear"},
            {"error_type": "function_calling_llm", "retry_count": 1, "backoff": "none"}
        ]
        
        for strategy in strategies:
            recovery_plan = flow_manager_mock._criar_plano_recuperacao(strategy["error_type"])
            
            assert recovery_plan["retry_count"] == strategy["retry_count"]
            assert recovery_plan["backoff"] == strategy["backoff"]

if __name__ == "__main__":
    pytest.main([__file__, "-v"]) 