"""
Testes unitários para validação dos outputs das crews.

Este módulo testa se os outputs das crews estão sendo
validados corretamente pelos modelos Pydantic.
"""

import pytest
import json
from datetime import datetime

from src.subjective_question_generation.models.crew_outputs import (
    QuestionCrewOutput, 
    AnswerCrewOutput
    # FormatterCrewOutput REMOVIDO - substituído por formatação determinística
)

class TestQuestionCrew:
    """Testes para a Question Crew."""
    
    @pytest.fixture
    def mock_question_crew_output(self):
        """Output mock da Question Crew."""
        return {
            "id_materia": "DIR_CONST_001",
            "disciplina": "Direito Constitucional",
            "texto_apoio": "A Constituição Federal de 1988...",
            "tipo_texto_apoio": "situação hipotética",
            "perguntas": [
                "Analise a situação apresentada sob a ótica dos direitos fundamentais"
            ],
            "topicos_avaliacao": [
                {
                    "topico_principal": "Direitos Fundamentais",
                    "subtopicos": ["Direitos individuais", "Garantias constitucionais"],
                    "relevancia": "alta"
                }
            ]
        }
    
    def test_question_crew_output_validation(self, mock_question_crew_output):
        """Testa se o output da Question Crew é válido."""
        output = QuestionCrewOutput.model_validate(mock_question_crew_output)
        
        assert output.disciplina == "Direito Constitucional"
        assert len(output.perguntas) == 1
        assert len(output.topicos_avaliacao) == 1
    
    def test_question_crew_required_fields(self):
        """Testa se campos obrigatórios são validados."""
        # Teste sem campos obrigatórios deve falhar
        with pytest.raises(ValueError):
            QuestionCrewOutput.model_validate({})
    
    def test_question_crew_json_serialization(self, mock_question_crew_output):
        """Testa serialização JSON do output."""
        output = QuestionCrewOutput.model_validate(mock_question_crew_output)
        json_str = output.model_dump_json()
        
        # Deve ser possível deserializar
        parsed = json.loads(json_str)
        assert parsed["disciplina"] == "Direito Constitucional"
    
    @pytest.mark.parametrize("disciplina", [
        "Direito Constitucional",
        "Direito Civil", 
        "Direito Penal",
        "Direito Administrativo"
    ])
    def test_question_crew_different_disciplines(self, disciplina, mock_question_crew_output):
        """Testa Question Crew com diferentes disciplinas."""
        mock_question_crew_output["disciplina"] = disciplina
        output = QuestionCrewOutput.model_validate(mock_question_crew_output)
        
        assert output.disciplina == disciplina

class TestAnswerCrew:
    """Testes para a Answer Crew."""
    
    @pytest.fixture
    def mock_answer_crew_output(self):
        """Output mock da Answer Crew."""
        return {
            "question_crew_id": "test_question_123",
            "padrao_resposta": "O candidato deve demonstrar conhecimento dos direitos fundamentais, explicando sua aplicação na situação apresentada..."
        }
    
    def test_answer_crew_output_validation(self, mock_answer_crew_output):
        """Testa se o output da Answer Crew é válido."""
        output = AnswerCrewOutput.model_validate(mock_answer_crew_output)
        
        assert output.question_crew_id == "test_question_123"
        assert output.padrao_resposta is not None
        assert len(output.padrao_resposta) > 0
    
    def test_answer_crew_required_fields(self):
        """Testa se campos obrigatórios são validados."""
        # Teste sem campos obrigatórios deve falhar
        with pytest.raises(ValueError):
            AnswerCrewOutput.model_validate({})
    
    def test_answer_crew_padrao_resposta_content(self, mock_answer_crew_output):
        """Testa se o padrão de resposta tem conteúdo significativo."""
        # Teste com resposta válida
        output = AnswerCrewOutput.model_validate(mock_answer_crew_output)
        assert isinstance(output.padrao_resposta, str)
        assert len(output.padrao_resposta) > 10  # Deve ter conteúdo mínimo
        
        # Teste com resposta vazia
        mock_answer_crew_output["padrao_resposta"] = ""
        output = AnswerCrewOutput.model_validate(mock_answer_crew_output)
        assert output.padrao_resposta == ""

# CLASSE REMOVIDA - FormatterCrew foi substituída por formatação determinística
# class TestFormatterCrew:
#     """Testes para a Formatter Crew - REMOVIDOS após implementação determinística."""

class TestCrewIntegration:
    """Testes de integração entre crews."""
    
    def test_data_flow_between_crews(self):
        """Testa o fluxo de dados entre crews."""
        # Question Crew output
        question_data = {
            "id_materia": "test_001",
            "disciplina": "Direito Constitucional", 
            "texto_apoio": "Teste",
            "tipo_texto_apoio": "situação hipotética",
            "perguntas": ["Pergunta teste"],
            "topicos_avaliacao": []
        }
        
        question_output = QuestionCrewOutput.model_validate(question_data)
        
        # Answer Crew deve poder usar dados da Question Crew
        answer_data = {
            "question_crew_id": str(question_output.timestamp),
            "padrao_resposta": "Resposta teste",
            "cobertura_topicos": 0.8
        }
        
        answer_output = AnswerCrewOutput.model_validate(answer_data)
        
        # Formatação agora é determinística - FormatterCrew foi removida
        # O formatador_deterministico.py usa diretamente question_output e answer_output
        
        # Verificar que os dados fluem corretamente entre crews
        assert answer_data["question_crew_id"] == str(question_output.timestamp)
        assert question_output.disciplina == "Direito Constitucional"
        assert answer_output.padrao_resposta == "Resposta teste"

# Função para executar testes específicos de uma crew
def run_specific_crew_tests(crew_name: str):
    """
    Executa testes específicos para uma crew.
    
    Args:
        crew_name: Nome da crew (question, answer, formatter)
    """
    if crew_name.lower() == "question":
        pytest.main([__file__ + "::TestQuestionCrew", "-v"])
    elif crew_name.lower() == "answer":
        pytest.main([__file__ + "::TestAnswerCrew", "-v"])
    elif crew_name.lower() == "formatter":
        print("FormatterCrew foi removida - use formatação determinística")
    else:
        print(f"Crew '{crew_name}' não reconhecida. Use: question, answer, formatter")

if __name__ == "__main__":
    # Executar todos os testes
    pytest.main([__file__, "-v"]) 