import asyncio
import logging
from pathlib import Path
from datetime import datetime

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from .models.flow_models import FlowInput
from .models.base import TipoQuestao, TipoPeca
from .main import executar_fluxo_principal

async def run_flow(flow_input: FlowInput):
    """
    Executa o fluxo de geração de questão.
    
    Args:
        flow_input: Dados de entrada com disciplina e configurações
        
    Returns:
        Resultado da execução
    """
    print(f"🚀 Iniciando geração de questão...")
    print(f"📚 Disciplina: {flow_input.disciplina}")
    print(f"📋 Tipo: {flow_input.tipo_questao.value}")
    if flow_input.tipo_peca:
        print(f"⚖️  Peça: {flow_input.tipo_peca.value}")
    print(f"🔢 Perguntas: {flow_input.numero_perguntas}")
    
    start_time = datetime.now()
    
    try:
        # Executar fluxo
        resultado = await executar_fluxo_principal(flow_input)
        
        # Calcular tempo
        execution_time = (datetime.now() - start_time).total_seconds()
        
        # Exibir resultado
        print("\n" + "="*70)
        print("📋 RESULTADO DA EXECUÇÃO")
        print("="*70)
        print(f"Status: {resultado.status}")
        print(f"Mensagem: {resultado.mensagem}")
        
        if resultado.questao:
            print(f"\n🎯 Questão gerada com sucesso!")
            print(f"   ID: {resultado.questao.id_questao}")
            print(f"   Disciplina: {resultado.questao.disciplina}")
            print(f"   Tipo: {resultado.questao.tipo_questao.value}")
            
            if hasattr(resultado, 'arquivo_salvo') and resultado.arquivo_salvo:
                print(f"   📁 Arquivo: {resultado.arquivo_salvo}")
        
        print(f"\n⏱️  Tempo de execução: {execution_time:.2f}s")
        print("="*70)
        
        return resultado
        
    except Exception as e:
        print(f"\n❌ Erro durante a execução: {str(e)}")
        raise

if __name__ == "__main__":
    
    payload = FlowInput(
        disciplina="Direito Civil",
        tipo_questao=TipoQuestao.PECA,
        tipo_peca=TipoPeca.CONTESTACAO,
        numero_perguntas=2,
        environment="prod"
    )
    
    resultado = asyncio.run(run_flow(payload))
    print("\n✅ Execução finalizada!") 