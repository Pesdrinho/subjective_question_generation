"""
Teste do Novo Fluxo LangGraph

Script simples para testar o novo fluxo e verificar se tudo está funcionando.
"""

from loguru import logger
import sys
import os

# Adicionar path para imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

def test_novo_fluxo():
    """Testa o novo fluxo com dados básicos."""
    
    try:
        # Configurar logging
        logger.remove()
        logger.add(sys.stdout, level="INFO", format="{time:HH:mm:ss} | {level} | {message}")
        
        logger.info("🧪 INICIANDO TESTE DO NOVO FLUXO")
        
        # Importar função única
        from .questao_flow import run_flow
        
        # Parâmetros de teste
        disciplina = "Direito Civil"
        tipo_questao = "padrao"
        numero_perguntas = 2
        environment = "test"
        
        logger.info("📋 Parâmetros de teste:")
        logger.info(f"  Disciplina: {disciplina}")
        logger.info(f"  Tipo: {tipo_questao}")
        logger.info(f"  Perguntas: {numero_perguntas}")
        logger.info(f"  Environment: {environment}")
        
        # Executar fluxo usando função única
        logger.info("🚀 Executando fluxo usando run_flow...")
        questao_final = run_flow(
            disciplina=disciplina,
            tipo_questao=tipo_questao,
            numero_perguntas=numero_perguntas,
            environment=environment
        )
        
        # Verificar resultado
        logger.info("✅ TESTE CONCLUÍDO COM SUCESSO!")
        logger.info("📊 RESULTADO:")
        logger.info(f"  ID: {questao_final.id_questao}")
        logger.info(f"  Disciplina: {questao_final.disciplina}")
        logger.info(f"  Texto apoio: {len(questao_final.texto_apoio)} chars")
        logger.info(f"  Perguntas: {len(questao_final.perguntas)}")
        logger.info(f"  Padrão resposta: {len(questao_final.padrao_resposta)} chars")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ TESTE FALHOU: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    success = test_novo_fluxo()
    if success:
        print("\n🎉 Teste passou! O novo fluxo está funcionando.")
    else:
        print("\n💥 Teste falhou! Verifique os logs acima.") 