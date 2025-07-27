#!/usr/bin/env python
"""
Script principal para execução do sistema de geração de questões jurídicas.

VERSÃO SIMPLIFICADA: Usa FlowInput e FlowOutput conforme documentação CrewAI.
"""

import asyncio
from pathlib import Path
import sys
import os

# Adicionar path do projeto
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from .flow_executor import run_flow
from .models.flow_models import FlowInput
from .models.base import TipoQuestao, TipoPeca

def main():
    """Função principal simplificada."""
    print("🚀 Sistema de Geração de Questões Jurídicas")
    
    # Criar FlowInput com parâmetros padrão
    flow_input = FlowInput(
        disciplina="Direito Penal",
        tipo_questao=TipoQuestao.PADRAO,
        tipo_peca=None
    )
    
    print(f"📚 Disciplina: {flow_input.disciplina}")
    print(f"📋 Tipo: {flow_input.tipo_questao.value}")
    print(f"⚖️ Peça: {flow_input.tipo_peca.value if flow_input.tipo_peca else 'N/A'}")
    print()
    
    # Executar flow via run_flow (função unificada)
    resultado = run_flow(flow_input)
    
    # Exibir resultado
    if resultado.status == "success":
        print(f"✅ Questão gerada com sucesso!")
        print(f"⏱️ Tempo: {resultado.tempo_execucao:.2f}s")
        print(f"📁 Arquivo: {resultado.arquivo_salvo}")
    else:
        print(f"❌ Erro na execução: {resultado.status}")
        
    return resultado

if __name__ == "__main__":
    resultado = main() 