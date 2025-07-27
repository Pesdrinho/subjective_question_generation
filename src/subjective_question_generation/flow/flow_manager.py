"""
Flow Manager - Gerenciador simplificado de fluxos conforme documentação CrewAI.

Coordena a execução do QuestaoFlow usando FlowInput e FlowOutput.
"""

import time
from typing import Dict, Any

from ..logging import FlowLogger
from ..models.flow_models import FlowInput, FlowOutput
from .questao_flow import QuestaoFlow

class FlowManager:
    """
    Gerenciador simplificado de fluxos conforme documentação CrewAI.
    """
    
    def __init__(self, logger: FlowLogger = None):
        self.logger = logger or FlowLogger()
    
    def executar_fluxo(self, flow_input: FlowInput) -> FlowOutput:
        """
        Executa o fluxo usando FlowInput e retornando FlowOutput.
        
        Args:
            flow_input: Entrada do fluxo conforme documentação CrewAI
            
        Returns:
            FlowOutput: Resultado da execução
        """
        start_time = time.time()
        
        self.logger.info("🚀 Executando flow com FlowInput...")
        self.logger.info(f"📚 Disciplina: {flow_input.disciplina}")
        self.logger.info(f"📋 Tipo: {flow_input.tipo_questao.value}")
        if flow_input.tipo_peca:
            self.logger.info(f"⚖️ Peça: {flow_input.tipo_peca.value}")
        
        try:
            # Criar e executar QuestaoFlow
            questao_flow = QuestaoFlow(logger=self.logger)
            
            # Executar flow com FlowInput
            resultado = questao_flow.kickoff(inputs=flow_input.model_dump())
            
            # O resultado já deve ser um FlowOutput
            if isinstance(resultado, FlowOutput):
                tempo_total = time.time() - start_time
                resultado.tempo_execucao = tempo_total
                
                self.logger.info(f"✅ FLUXO COMPLETO EM {tempo_total:.2f}s")
                self.logger.info(f"📋 Status: {resultado.status}")
                
                return resultado
            else:
                # Fallback se resultado não for FlowOutput
                tempo_total = time.time() - start_time
                return FlowOutput(
                    questao_gerada={"erro": "Resultado inválido"},
                    tempo_execucao=tempo_total,
                    status="error",
                    arquivo_salvo=""
                )
                
        except Exception as e:
            tempo_total = time.time() - start_time
            self.logger.error(f"❌ Erro no flow: {str(e)}")
            
            return FlowOutput(
                questao_gerada={"erro": str(e)},
                tempo_execucao=tempo_total,
                status="error",
                arquivo_salvo=""
            ) 