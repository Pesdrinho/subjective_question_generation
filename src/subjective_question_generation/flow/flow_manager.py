"""
Flow Manager - Gerenciador simplificado de fluxos conforme documentação CrewAI.

Coordena a execução do QuestaoFlow usando FlowInput e FlowOutput.
"""

import time
from typing import Dict, Any

from ..flow_logging import FlowLogger
from ..models.schemas import FlowInput
from .questao_flow import run_flow

class FlowManager:
    """
    Gerenciador simplificado de fluxos conforme documentação CrewAI.
    """
    
    def __init__(self, logger: FlowLogger = None):
        self.logger = logger or FlowLogger()
    
    def executar_fluxo(self, flow_input: FlowInput) -> Dict[str, Any]:
        """
        Executa o fluxo usando FlowInput e retornando FlowOutput.
        
        Args:
            flow_input: Entrada do fluxo conforme documentação CrewAI
            
        Returns:
            dict: Resultado da execução
        """
        start_time = time.time()
        
        self.logger.info("🚀 Executando flow com FlowInput...")
        self.logger.info(f"📚 Disciplina: {flow_input.disciplina}")
        self.logger.info(f"📋 Tipo: {flow_input.tipo_questao.value}")
        if flow_input.tipo_peca:
            self.logger.info(f"⚖️ Peça: {flow_input.tipo_peca.value}")
        
        try:
            # Executar usando função run_flow
            self.logger.info("🔄 Executando via run_flow (LangGraph puro)")
            
            questao_final = run_flow(
                disciplina=flow_input.disciplina,
                tipo_questao=flow_input.tipo_questao.value if hasattr(flow_input.tipo_questao, 'value') else str(flow_input.tipo_questao),
                tipo_peca=flow_input.tipo_peca.value if flow_input.tipo_peca and hasattr(flow_input.tipo_peca, 'value') else str(flow_input.tipo_peca) if flow_input.tipo_peca else None,
            )
            
            # Converter QuestaoJuridica para dict compatível
            resultado = questao_final.model_dump() if hasattr(questao_final, 'model_dump') else questao_final.__dict__
            
            # O resultado deve ser um dict
            if isinstance(resultado, dict):
                tempo_total = time.time() - start_time
                resultado["tempo_execucao"] = tempo_total
                
                self.logger.info(f"✅ FLUXO COMPLETO EM {tempo_total:.2f}s")
                self.logger.info(f"📋 Status: {resultado.get('status', 'unknown')}")
                
                return resultado
            else:
                # Fallback se resultado não for dict
                tempo_total = time.time() - start_time
                return {
                    "questao_gerada": {"erro": "Resultado inválido"},
                    "tempo_execucao": tempo_total,
                    "status": "error",
                    "arquivo_salvo": ""
                }
                
        except Exception as e:
            tempo_total = time.time() - start_time
            self.logger.error(f"❌ Erro no flow: {str(e)}")
            
            return {
                "questao_gerada": {"erro": str(e)},
                "tempo_execucao": tempo_total,
                "status": "error",
                "arquivo_salvo": ""
            } 