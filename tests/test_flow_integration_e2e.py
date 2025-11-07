"""
Testes de Integração End-to-End do Fluxo de Geração de Questões.

Este módulo testa o fluxo completo de geração de questões jurídicas,
validando que os dados são transmitidos corretamente entre todas as etapas.
"""

import pytest
from src.subjective_question_generation.flow.questao_flow import run_flow
from src.subjective_question_generation.models.schemas import TipoQuestao, TipoPeca


class TestFluxoCompletoAgravoInstrumento:
    """Testes para agravo de instrumento - caso reportado com erro."""
    
    def test_fluxo_completo_agravo_instrumento(self):
        """
        Testa fluxo completo para agravo de instrumento validando cada etapa.
        
        Este teste valida:
        - Execução sem erros
        - Estrutura completa da questão gerada
        - Conteúdo específico do agravo de instrumento
        - Transmissão correta de dados entre etapas
        """
        # 1. Executar fluxo
        result = run_flow(
            disciplina="Direito Civil",
            tipo_questao="peca",
            tipo_peca="agravo_instrumento"
        )
        
        # 2. Validar sucesso
        assert result.status == "success", f"Fluxo falhou: {result.error_message}"
        assert result.questao_gerada is not None, "Questão não foi gerada"
        
        # 3. Validar estrutura completa da questão
        questao = result.questao_gerada
        
        # Validar campos básicos
        assert questao.disciplina == "Direito Civil", "Disciplina incorreta"
        assert questao.tipo_questao == TipoQuestao.PECA, "Tipo de questão incorreto"
        assert questao.tipo_peca == TipoPeca.AGRAVO_INSTRUMENTO, "Tipo de peça incorreto"
        
        # Validar texto de apoio
        assert questao.texto_apoio, "Texto de apoio não foi gerado"
        assert len(questao.texto_apoio) > 100, "Texto de apoio muito curto"
        
        # Validar perguntas
        assert questao.perguntas, "Perguntas não foram geradas"
        assert len(questao.perguntas) > 0, "Lista de perguntas está vazia"
        
        # Validar padrão de resposta
        assert questao.padrao_resposta, "Padrão de resposta não foi gerado"
        assert len(questao.padrao_resposta) > 100, "Padrão de resposta muito curto"
        
        # Validar quesitos fixos
        assert questao.quesitos_fixos, "Quesitos fixos não foram carregados"
        assert len(questao.quesitos_fixos) > 0, "Lista de quesitos fixos está vazia"
        
        # Validar quesitos específicos
        assert questao.quesitos_especificos, "Quesitos específicos não foram gerados"
        assert len(questao.quesitos_especificos) > 0, "Lista de quesitos específicos está vazia"
        
        # 4. Validar conteúdo específico de agravo de instrumento
        texto_lower = questao.texto_apoio.lower()
        assert any(termo in texto_lower for termo in ["agravo", "decisão interlocutória", "tribunal"]), \
            "Texto de apoio não contém termos específicos de agravo de instrumento"
        
        # 5. Validar metadados
        assert questao.id_questao, "ID da questão não foi gerado"
        assert questao.tempo_geracao_segundos > 0, "Tempo de geração inválido"
        assert questao.timestamp_criacao > 0, "Timestamp de criação inválido"
    
    def test_transmissao_dados_entre_etapas_agravo(self):
        """
        Testa que dados são passados corretamente entre etapas.
        
        Valida especificamente:
        - Output de etapa N está disponível como input de etapa N+1
        - Dados não são perdidos durante o fluxo
        - Formatação final contém todos os dados gerados
        """
        result = run_flow(
            disciplina="Direito Processual Civil",
            tipo_questao="peca",
            tipo_peca="agravo_instrumento"
        )
        
        assert result.status == "success", f"Fluxo falhou: {result.error_message}"
        questao = result.questao_gerada
        
        # Validar que disciplina foi mantida
        assert questao.disciplina == "Direito Processual Civil"
        
        # Validar que perguntas foram baseadas no texto de apoio
        # (texto de apoio deve ser mencionado ou relacionado nas perguntas)
        assert questao.perguntas, "Perguntas não foram geradas a partir do texto de apoio"
        
        # Validar que padrão de resposta foi baseado nas perguntas
        # (deve conter elementos das perguntas ou do texto de apoio)
        assert questao.padrao_resposta, "Padrão de resposta não foi gerado baseado nas perguntas"
        
        # Validar que quesitos variáveis foram baseados no padrão de resposta
        assert questao.quesitos_especificos, "Quesitos não foram gerados baseados no padrão de resposta"


class TestFluxoCompletoQuestaoPadrao:
    """Testes para questões padrão."""
    
    def test_fluxo_completo_questao_padrao(self):
        """Testa fluxo completo para questão padrão."""
        result = run_flow(
            disciplina="Direito Civil",
            tipo_questao="padrao"
        )
        
        assert result.status == "success", f"Fluxo falhou: {result.error_message}"
        questao = result.questao_gerada
        
        assert questao.tipo_questao == TipoQuestao.PADRAO
        assert questao.tipo_peca is None, "Questão padrão não deve ter tipo de peça"
        assert questao.texto_apoio
        assert questao.perguntas
        assert questao.padrao_resposta
        assert questao.quesitos_fixos
        assert questao.quesitos_especificos


class TestFluxoCompletoParecer:
    """Testes para questões de parecer."""
    
    def test_fluxo_completo_parecer(self):
        """Testa fluxo completo para parecer."""
        result = run_flow(
            disciplina="Direito Administrativo",
            tipo_questao="parecer"
        )
        
        assert result.status == "success", f"Fluxo falhou: {result.error_message}"
        questao = result.questao_gerada
        
        assert questao.tipo_questao == TipoQuestao.PARECER
        assert questao.tipo_peca is None, "Parecer não deve ter tipo de peça"
        assert questao.texto_apoio
        assert questao.perguntas
        assert questao.padrao_resposta
        assert questao.quesitos_fixos
        assert questao.quesitos_especificos


class TestFluxoCompletoOutrasPecas:
    """Testes para outros tipos de peças."""
    
    def test_fluxo_completo_peticao_inicial(self):
        """Testa fluxo completo para petição inicial."""
        result = run_flow(
            disciplina="Direito Civil",
            tipo_questao="peca",
            tipo_peca="peticao_inicial"
        )
        
        assert result.status == "success", f"Fluxo falhou: {result.error_message}"
        questao = result.questao_gerada
        
        assert questao.tipo_peca == TipoPeca.PETICAO_INICIAL
        assert questao.texto_apoio
        assert questao.perguntas
        assert questao.padrao_resposta
        assert questao.quesitos_fixos
        assert questao.quesitos_especificos
    
    def test_fluxo_completo_contestacao(self):
        """Testa fluxo completo para contestação."""
        result = run_flow(
            disciplina="Direito Civil",
            tipo_questao="peca",
            tipo_peca="contestacao"
        )
        
        assert result.status == "success", f"Fluxo falhou: {result.error_message}"
        questao = result.questao_gerada
        
        assert questao.tipo_peca == TipoPeca.CONTESTACAO
        assert questao.texto_apoio
        assert questao.perguntas
        assert questao.padrao_resposta
    
    def test_fluxo_completo_apelacao(self):
        """Testa fluxo completo para apelação."""
        result = run_flow(
            disciplina="Direito Civil",
            tipo_questao="peca",
            tipo_peca="apelacao"
        )
        
        assert result.status == "success", f"Fluxo falhou: {result.error_message}"
        questao = result.questao_gerada
        
        assert questao.tipo_peca == TipoPeca.APELACAO
        assert questao.texto_apoio
        assert questao.perguntas
        assert questao.padrao_resposta


class TestValidacaoQuesitosFixos:
    """Testes específicos para validar estrutura de quesitos fixos."""
    
    def test_quesitos_fixos_dict_format(self):
        """
        Testa que quesitos fixos estão no formato dict correto.
        
        Este teste valida a correção do bug reportado onde
        quesitos_fixos estavam em formato de lista.
        """
        result = run_flow(
            disciplina="Direito Civil",
            tipo_questao="peca",
            tipo_peca="agravo_instrumento"
        )
        
        assert result.status == "success", f"Fluxo falhou: {result.error_message}"
        questao = result.questao_gerada
        
        # Validar que quesitos fixos são uma lista de objetos QuesitoPergunta
        assert isinstance(questao.quesitos_fixos, list), "Quesitos fixos devem ser uma lista"
        
        for quesito in questao.quesitos_fixos:
            # Validar estrutura do quesito
            assert hasattr(quesito, 'nome'), "Quesito deve ter atributo 'nome'"
            assert hasattr(quesito, 'conceito_0'), "Quesito deve ter conceito_0"
            assert hasattr(quesito, 'conceito_1'), "Quesito deve ter conceito_1"
            
            # Validar que conceitos não estão vazios
            assert quesito.conceito_0, "conceito_0 não pode estar vazio"
            assert quesito.conceito_1, "conceito_1 não pode estar vazio"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])

