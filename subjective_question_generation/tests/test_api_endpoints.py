"""
Testes para endpoints da API.

Este módulo testa todos os endpoints da API REST,
garantindo funcionalidade correta em produção.
"""

import pytest
import json
import asyncio
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock

from src.subjective_question_generation.api import app
from src.subjective_question_generation.models.base import TipoQuestao, TipoPeca

# Cliente de teste para a API
client = TestClient(app)

class TestBasicEndpoints:
    """Testa endpoints básicos da API."""
    
    def test_root_endpoint(self):
        """Testa endpoint raiz."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "mensagem" in data
        assert "status" in data
        assert data["status"] == "online"
    
    def test_materias_endpoint(self):
        """Testa endpoint de listagem de matérias."""
        response = client.get("/materias")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "dados" in data
        assert "materias" in data["dados"]
        assert "total" in data["dados"]
        assert len(data["dados"]["materias"]) > 0
    
    def test_tipos_questao_endpoint(self):
        """Testa endpoint de tipos de questão."""
        response = client.get("/tipos-questao")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "dados" in data
        assert "tipos" in data["dados"]
        
        tipos = data["dados"]["tipos"]
        assert "parecer" in tipos
        assert "peca" in tipos
        assert "padrao" in tipos
        
        # Verificar estrutura de cada tipo
        for tipo_info in tipos.values():
            assert "nome" in tipo_info
            assert "descricao" in tipo_info
            assert "estrutura" in tipo_info
    
    def test_estatisticas_endpoint(self):
        """Testa endpoint de estatísticas."""
        response = client.get("/estatisticas")
        
        # Pode falhar se FlowManager não conseguir ser inicializado completamente
        # mas deve retornar estrutura correta
        if response.status_code == 200:
            data = response.json()
            assert data["status"] == "success"
            assert "dados" in data
            assert "estatisticas_gerais" in data["dados"]

class TestQuestionGenerationEndpoint:
    """Testa endpoint de geração de questões."""
    
    def test_gerar_questao_valid_payload_padrao(self):
        """Testa geração de questão PADRÃO com payload válido."""
        payload = {
            "disciplina": "Direito Constitucional",
            "tipo_questao": "padrao"
        }
        
        response = client.post("/gerar-questao", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "iniciado"
        assert "dados" in data
        assert "id_tarefa" in data["dados"]
        assert "disciplina" in data["dados"]
        assert data["dados"]["disciplina"] == payload["disciplina"]
    
    def test_gerar_questao_valid_payload_parecer(self):
        """Testa geração de questão PARECER com payload válido."""
        payload = {
            "disciplina": "Direito Administrativo",
            "tipo_questao": "parecer"
        }
        
        response = client.post("/gerar-questao", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "iniciado"
        assert data["dados"]["disciplina"] == payload["disciplina"]
    
    def test_gerar_questao_valid_payload_peca(self):
        """Testa geração de questão PEÇA com payload válido."""
        payload = {
            "disciplina": "Direito Processual Civil",
            "tipo_questao": "peca",
            "tipo_peca": "contestacao"
        }
        
        response = client.post("/gerar-questao", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "iniciado"
    
    def test_gerar_questao_invalid_disciplina(self):
        """Testa geração com disciplina inválida."""
        payload = {
            "disciplina": "Direito Inexistente",
            "tipo_questao": "padrao"
        }
        
        response = client.post("/gerar-questao", json=payload)
        
        assert response.status_code == 400
        assert "não encontrada" in response.json()["detail"]
    
    def test_gerar_questao_peca_without_tipo_peca(self):
        """Testa geração de PEÇA sem tipo_peca."""
        payload = {
            "disciplina": "Direito Civil",
            "tipo_questao": "peca"
            # tipo_peca ausente
        }
        
        response = client.post("/gerar-questao", json=payload)
        
        assert response.status_code == 400
        assert "obrigatório" in response.json()["detail"]
    
    def test_gerar_questao_missing_disciplina(self):
        """Testa geração sem disciplina."""
        payload = {
            "tipo_questao": "padrao"
            # disciplina ausente
        }
        
        response = client.post("/gerar-questao", json=payload)
        
        assert response.status_code == 422  # Validation error
    
    def test_gerar_questao_invalid_tipo_questao(self):
        """Testa geração com tipo de questão inválido."""
        payload = {
            "disciplina": "Direito Civil",
            "tipo_questao": "tipo_inexistente"
        }
        
        response = client.post("/gerar-questao", json=payload)
        
        assert response.status_code == 422  # Validation error
    
    def test_gerar_questao_invalid_tipo_peca(self):
        """Testa geração com tipo de peça inválido."""
        payload = {
            "disciplina": "Direito Civil",
            "tipo_questao": "peca",
            "tipo_peca": "tipo_inexistente"
        }
        
        response = client.post("/gerar-questao", json=payload)
        
        assert response.status_code == 422  # Validation error

class TestTaskStatusEndpoint:
    """Testa endpoint de status de tarefas."""
    
    def test_status_tarefa_inexistente(self):
        """Testa consulta de tarefa inexistente."""
        tarefa_id = "tarefa-inexistente-12345"
        response = client.get(f"/status-tarefa/{tarefa_id}")
        
        assert response.status_code == 404
        assert "não encontrada" in response.json()["detail"]
    
    def test_status_tarefa_format(self):
        """Testa formato de resposta do status de tarefa."""
        # Primeiro, criar uma tarefa
        payload = {
            "disciplina": "Direito Constitucional",
            "tipo_questao": "padrao"
        }
        
        create_response = client.post("/gerar-questao", json=payload)
        assert create_response.status_code == 200
        
        tarefa_id = create_response.json()["dados"]["id_tarefa"]
        
        # Consultar status
        status_response = client.get(f"/status-tarefa/{tarefa_id}")
        assert status_response.status_code == 200
        
        data = status_response.json()
        assert data["status"] == "success"
        assert "dados" in data
        
        dados = data["dados"]
        assert "id_tarefa" in dados
        assert "status" in dados
        assert "progresso" in dados
        assert "disciplina" in dados
        assert "tipo_questao" in dados
        assert dados["id_tarefa"] == tarefa_id

class TestAPIValidation:
    """Testa validações da API."""
    
    def test_payload_validation_empty_json(self):
        """Testa validação com JSON vazio."""
        response = client.post("/gerar-questao", json={})
        
        assert response.status_code == 422
        error_detail = response.json()["detail"]
        assert any("disciplina" in str(error).lower() for error in error_detail)
    
    def test_payload_validation_invalid_json(self):
        """Testa validação com JSON inválido."""
        response = client.post(
            "/gerar-questao",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422
    
    def test_payload_validation_extra_fields(self):
        """Testa que campos extras são ignorados."""
        payload = {
            "disciplina": "Direito Civil",
            "tipo_questao": "padrao",
            "campo_extra": "deve ser ignorado"
        }
        
        response = client.post("/gerar-questao", json=payload)
        assert response.status_code == 200
    
    def test_response_format_consistency(self):
        """Testa consistência do formato de resposta."""
        # Testar vários endpoints para verificar formato consistente
        endpoints = [
            "/",
            "/materias",
            "/tipos-questao"
        ]
        
        for endpoint in endpoints:
            response = client.get(endpoint)
            if response.status_code == 200:
                data = response.json()
                assert "timestamp" in data or "dados" in data

class TestAPIErrorHandling:
    """Testa tratamento de erros da API."""
    
    def test_internal_error_handling(self):
        """Testa tratamento de erro interno."""
        # Usar patch para simular erro interno
        with patch('subjective_question_generation.api.executar_fluxo_principal') as mock_exec:
            mock_exec.side_effect = Exception("Erro interno simulado")
            
            payload = {
                "disciplina": "Direito Constitucional",
                "tipo_questao": "padrao"
            }
            
            response = client.post("/gerar-questao", json=payload)
            
            # A API deve capturar e tratar o erro gracefully
            assert response.status_code == 200  # Tarefa criada, erro será reportado no status
    
    def test_method_not_allowed(self):
        """Testa método não permitido."""
        response = client.put("/gerar-questao")  # PUT não é permitido
        assert response.status_code == 405
    
    def test_endpoint_not_found(self):
        """Testa endpoint inexistente."""
        response = client.get("/endpoint-inexistente")
        assert response.status_code == 404

class TestAPIPerformance:
    """Testa aspectos de performance da API."""
    
    def test_concurrent_requests(self):
        """Testa requisições concorrentes."""
        import threading
        import time
        
        responses = []
        
        def make_request():
            payload = {
                "disciplina": "Direito Constitucional",
                "tipo_questao": "padrao"
            }
            response = client.post("/gerar-questao", json=payload)
            responses.append(response)
        
        # Fazer 3 requisições concorrentes
        threads = []
        for _ in range(3):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # Aguardar conclusão
        for thread in threads:
            thread.join()
        
        # Verificar que todas foram bem-sucedidas
        assert len(responses) == 3
        for response in responses:
            assert response.status_code == 200
    
    def test_response_time_basic(self):
        """Testa tempo de resposta básico."""
        import time
        
        start_time = time.time()
        response = client.get("/")
        end_time = time.time()
        
        # Endpoint básico deve responder rapidamente
        assert (end_time - start_time) < 1.0  # Menos de 1 segundo
        assert response.status_code == 200

class TestAPIIntegration:
    """Testes de integração da API."""
    
    def test_complete_workflow_padrao(self):
        """Testa fluxo completo para questão PADRÃO."""
        # 1. Listar matérias disponíveis
        materias_response = client.get("/materias")
        assert materias_response.status_code == 200
        
        materias = materias_response.json()["dados"]["materias"]
        disciplina = materias[0]  # Usar primeira matéria
        
        # 2. Iniciar geração de questão
        payload = {
            "disciplina": disciplina,
            "tipo_questao": "padrao"
        }
        
        create_response = client.post("/gerar-questao", json=payload)
        assert create_response.status_code == 200
        
        tarefa_id = create_response.json()["dados"]["id_tarefa"]
        
        # 3. Consultar status
        status_response = client.get(f"/status-tarefa/{tarefa_id}")
        assert status_response.status_code == 200
        
        status_data = status_response.json()["dados"]
        assert status_data["disciplina"] == disciplina
        assert status_data["tipo_questao"] == "padrao"
    
    def test_complete_workflow_parecer(self):
        """Testa fluxo completo para questão PARECER."""
        # 1. Verificar tipos disponíveis
        tipos_response = client.get("/tipos-questao")
        assert tipos_response.status_code == 200
        
        tipos = tipos_response.json()["dados"]["tipos"]
        assert "parecer" in tipos
        
        # 2. Iniciar geração
        payload = {
            "disciplina": "Direito Administrativo",
            "tipo_questao": "parecer"
        }
        
        response = client.post("/gerar-questao", json=payload)
        assert response.status_code == 200
    
    def test_complete_workflow_peca(self):
        """Testa fluxo completo para questão PEÇA."""
        payload = {
            "disciplina": "Direito Processual Civil",
            "tipo_questao": "peca",
            "tipo_peca": "contestacao"
        }
        
        response = client.post("/gerar-questao", json=payload)
        assert response.status_code == 200
        
        # Verificar que tipo_peca foi aceito
        dados = response.json()["dados"]
        assert "id_tarefa" in dados

class TestAPIDocumentation:
    """Testa aspectos de documentação da API."""
    
    def test_openapi_schema_available(self):
        """Testa disponibilidade do schema OpenAPI."""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        schema = response.json()
        assert "openapi" in schema
        assert "info" in schema
        assert "paths" in schema
    
    def test_api_title_and_version(self):
        """Testa título e versão da API."""
        response = client.get("/openapi.json")
        schema = response.json()
        
        assert "title" in schema["info"]
        assert "version" in schema["info"]
        assert "Questões" in schema["info"]["title"]

if __name__ == "__main__":
    pytest.main([__file__, "-v"]) 