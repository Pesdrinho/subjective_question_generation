#!/usr/bin/env python
"""
Ponto de entrada principal para geração de questões jurídicas.

Executa o fluxo completo usando FlowInput/FlowOutput via run_flow.
"""

import os
from dotenv import load_dotenv

from .models.schemas import FlowInput, TipoQuestao, TipoPeca
from .flow.questao_flow import run_flow

def main():
    """
    Função principal que executa o fluxo de geração de questões.
    
    Returns:
        FlowResult: Resultado estruturado da execução
    """
    # Carregar variáveis de ambiente
    load_dotenv()
    
    print("🔥 SISTEMA DE GERAÇÃO DE QUESTÕES JURÍDICAS")
    print("=" * 50)
    
    # Configuração de entrada
    flow_input = FlowInput(
        disciplina="Direito Constitucional",
        tipo_questao=TipoQuestao.PECA,
        tipo_peca=TipoPeca.AGRAVO_INSTRUMENTO
    )
    
    print("📋 CONFIGURAÇÃO:")
    print(f"  📚 Disciplina: {flow_input.disciplina}")
    print(f"  📋 Tipo: {flow_input.tipo_questao.value}")
    
    # Executar flow via run_flow (função unificada)
    resultado = run_flow(
        disciplina=flow_input.disciplina,
        tipo_questao=flow_input.tipo_questao.value,
        tipo_peca=flow_input.tipo_peca.value if flow_input.tipo_peca else None,
    )
    
    # Exibir resultado
    if resultado.status == "success":
        print(f"✅ Questão gerada com sucesso!")
        print(f"⏱️ Tempo: {resultado.tempo_execucao:.2f}s")
        if resultado.questao_gerada:
            print(f"🆔 ID: {resultado.questao_gerada.id_questao}")
            print(f"📚 Disciplina: {resultado.questao_gerada.disciplina}")
        if resultado.arquivo_salvo:
            print(f"📁 Arquivo: {resultado.arquivo_salvo}")
    else:
        print(f"❌ Erro na execução: {resultado.error_type}")
        print(f"💬 Mensagem: {resultado.error_message}")
        print(f"⏱️ Tempo até erro: {resultado.tempo_execucao:.2f}s")
        
    return resultado

if __name__ == "__main__":
    resultado = main() 