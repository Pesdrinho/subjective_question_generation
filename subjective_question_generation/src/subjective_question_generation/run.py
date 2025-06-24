#!/usr/bin/env python3
"""
Script principal otimizado para execução do sistema de geração de questões jurídicas.

Este script serve como ponto de entrada limpo e intuitivo para o sistema refatorado,
com tratamento robusto de erros e interface melhorada.
"""

import sys
import asyncio
import logging
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

# Configurar path para imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("run")

# ===================================================================================================== #
#                                           CONFIGURAÇÕES                                              #
# ===================================================================================================== #

class SystemConfig:
    """Configurações centralizadas do sistema."""
    
    DEFAULT_SETTINGS = {
        "numero_perguntas": 2,
        "nivel_complexidade": "intermediário", 
        "environment": "prod",
        "timeout_seconds": 300
    }
    
    LLM_ERROR_PATTERNS = [
        "function_calling_llm",
        "NoneType.*llm",
        "API key not found",
        "Rate limit exceeded",
        "Connection timeout"
    ]

# ===================================================================================================== #
#                                         VALIDAÇÃO E SETUP                                            #
# ===================================================================================================== #

def verificar_ambiente() -> Dict[str, Any]:
    """
    Verifica se o ambiente está configurado corretamente.
    
    Returns:
        Dict com status da verificação
    """
    logger.info("🔍 Verificando ambiente do sistema...")
    
    resultado = {
        "dependencias_ok": True,
        "config_ok": True,
        "llm_ok": True,
        "problemas": []
    }
    
    # Verificar dependências obrigatórias
    dependencias = ["crewai", "pydantic", "fastapi"]
    for dep in dependencias:
        try:
            __import__(dep)
            logger.debug(f"✅ {dep} disponível")
        except ImportError:
            resultado["dependencias_ok"] = False
            resultado["problemas"].append(f"Dependência faltando: {dep}")
    
    # Verificar configuração de LLM
    try:
        import os
        if not os.getenv("OPENAI_API_KEY"):
            resultado["llm_ok"] = False
            resultado["problemas"].append("OPENAI_API_KEY não configurada")
    except Exception as e:
        resultado["config_ok"] = False
        resultado["problemas"].append(f"Erro de configuração: {e}")
    
    if resultado["problemas"]:
        logger.warning("⚠️ Problemas encontrados no ambiente")
        for problema in resultado["problemas"]:
            logger.warning(f"  - {problema}")
    else:
        logger.info("✅ Ambiente configurado corretamente")
    
    return resultado

def is_llm_error(error_message: str) -> bool:
    """
    Verifica se o erro está relacionado a problemas de LLM.
    
    Args:
        error_message: Mensagem de erro
        
    Returns:
        True se for erro de LLM
    """
    import re
    for pattern in SystemConfig.LLM_ERROR_PATTERNS:
        if re.search(pattern, str(error_message), re.IGNORECASE):
            return True
    return False

# ===================================================================================================== #
#                                      FUNÇÕES DE EXECUÇÃO                                             #
# ===================================================================================================== #

async def executar_questao_simples(disciplina: str, **kwargs) -> Dict[str, Any]:
    """
    Executa geração de uma única questão com parâmetros simplificados.
    
    Args:
        disciplina: Nome da disciplina jurídica
        **kwargs: Parâmetros opcionais (tipo_questao, tipo_peca, etc.)
        
    Returns:
        Resultado da execução
    """
    logger.info(f"🚀 Iniciando geração de questão para: {disciplina}")
    
    try:
        # Importar modelos e função principal
        from .models.flow_models import FlowInput, FlowOutput
        from .models.base import TipoQuestao, TipoPeca
        from .main import executar_fluxo_principal
        
        # Criar FlowInput com nova estrutura
        flow_input = FlowInput(
            disciplina=disciplina,
            tipo_questao=kwargs.get("tipo_questao", TipoQuestao.PADRAO),
            tipo_peca=kwargs.get("tipo_peca"),
            numero_perguntas=kwargs.get("numero_perguntas", 
                                      SystemConfig.DEFAULT_SETTINGS["numero_perguntas"]),
            nivel_complexidade=kwargs.get("nivel_complexidade", 
                                        SystemConfig.DEFAULT_SETTINGS["nivel_complexidade"]),
            environment=kwargs.get("environment", 
                                 SystemConfig.DEFAULT_SETTINGS["environment"])
        )
        
        logger.info(f"📋 Configuração: {flow_input.tipo_questao.value}, "
                   f"{flow_input.numero_perguntas} perguntas, {flow_input.nivel_complexidade}")
        
        # Executar fluxo principal
        start_time = datetime.now()
        resultado = await executar_fluxo_principal(flow_input)
        execution_time = (datetime.now() - start_time).total_seconds()
        
        # Processar resultado
        return {
            "status": resultado.status,
            "sucesso": resultado.status == "success",
            "questao": resultado.questao,
            "mensagem": resultado.mensagem,
            "arquivo_salvo": getattr(resultado, 'arquivo_salvo', None),
            "tempo_execucao": execution_time,
            "metadata": {
                "flow_id": resultado.flow_metadata.flow_id if resultado.flow_metadata else None,
                "tokens_utilizados": resultado.flow_metadata.total_tokens_used if resultado.flow_metadata else 0,
                "taxa_sucesso": resultado.flow_metadata.success_rate if resultado.flow_metadata else 0.0
            }
        }
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"❌ Erro durante execução: {error_msg}")
        
        # Categorizar tipo de erro
        error_type = "llm_error" if is_llm_error(error_msg) else "system_error"
        
        return {
            "status": "error",
            "sucesso": False,
            "questao": None,
            "mensagem": error_msg,
            "error_type": error_type,
            "tempo_execucao": 0,
            "metadata": {}
        }

async def executar_teste_sistema() -> bool:
    """
    Executa teste completo do sistema para verificar funcionamento.
    
    Returns:
        True se teste passou com sucesso
    """
    logger.info("🧪 Executando teste do sistema...")
    
    try:
        # Verificar ambiente primeiro
        env_check = verificar_ambiente()
        if not env_check["dependencias_ok"]:
            logger.error("❌ Dependências não atendidas")
            return False
        
        # Executar teste simples
        resultado = await executar_questao_simples(
            disciplina="Direito Constitucional",
            environment="test"
        )
        
        # Avaliar resultado
        if resultado["sucesso"]:
            logger.info("✅ Teste do sistema passou!")
            logger.info(f"   Tempo de execução: {resultado['tempo_execucao']:.2f}s")
            if resultado["questao"]:
                logger.info("   Questão gerada com sucesso")
            return True
        else:
            logger.error(f"❌ Teste falhou: {resultado['mensagem']}")
            if resultado.get("error_type") == "llm_error":
                logger.error("   Tipo: Erro de LLM - verifique configuração da API")
            return False
            
    except Exception as e:
        logger.error(f"❌ Erro no teste: {e}")
        return False

async def executar_lote_disciplinas(disciplinas: list, output_dir: str = "outputs/batch") -> Dict[str, Any]:
    """
    Executa geração em lote para múltiplas disciplinas.
    
    Args:
        disciplinas: Lista de disciplinas para processar
        output_dir: Diretório para salvar resultados
        
    Returns:
        Estatísticas do processamento
    """
    logger.info(f"🔄 Processando lote de {len(disciplinas)} disciplinas...")
    
    resultados = []
    sucessos = 0
    falhas = 0
    total_tempo = 0
    
    for i, disciplina in enumerate(disciplinas, 1):
        logger.info(f"[{i}/{len(disciplinas)}] Processando: {disciplina}")
        
        resultado = await executar_questao_simples(disciplina)
        resultados.append(resultado)
        total_tempo += resultado["tempo_execucao"]
        
        if resultado["sucesso"]:
            sucessos += 1
            logger.info(f"   ✅ Sucesso ({resultado['tempo_execucao']:.1f}s)")
        else:
            falhas += 1
            logger.warning(f"   ❌ Falha: {resultado['mensagem'][:50]}...")
    
    # Compilar estatísticas
    stats = {
        "total_processado": len(disciplinas),
        "sucessos": sucessos,
        "falhas": falhas,
        "taxa_sucesso": sucessos / len(disciplinas) if disciplinas else 0,
        "tempo_total": total_tempo,
        "tempo_medio": total_tempo / len(disciplinas) if disciplinas else 0,
        "resultados": resultados
    }
    
    logger.info(f"📊 Lote concluído - Taxa de sucesso: {stats['taxa_sucesso']:.1%}")
    return stats

# ===================================================================================================== #
#                                        INTERFACE DO USUÁRIO                                          #
# ===================================================================================================== #

def solicitar_disciplina_interativo() -> str:
    """
    Solicita disciplina ao usuário de forma interativa.
    
    Returns:
        Disciplina escolhida
    """
    try:
        from .constants import MATERIAS_OPCOES
    except ImportError:
        logger.error("❌ Não foi possível carregar lista de matérias")
        return "Direito Constitucional"  # fallback
    
    print("\n" + "="*60)
    print("   GERADOR DE QUESTÕES JURÍDICAS - NOVA ESTRUTURA")
    print("="*60)
    print("\n📚 Disciplinas disponíveis:")
    
    for i, materia in enumerate(MATERIAS_OPCOES, 1):
        print(f"  {i:2d}. {materia}")
    
    while True:
        try:
            escolha = input(f"\n🎯 Escolha a disciplina (1-{len(MATERIAS_OPCOES)}) ou digite o nome: ").strip()
            
            # Tentar como número
            if escolha.isdigit():
                index = int(escolha) - 1
                if 0 <= index < len(MATERIAS_OPCOES):
                    disciplina = MATERIAS_OPCOES[index]
                    print(f"✅ Disciplina selecionada: {disciplina}")
                    return disciplina
                else:
                    print("❌ Número inválido. Tente novamente.")
                    continue
            
            # Tentar como nome (busca parcial)
            for materia in MATERIAS_OPCOES:
                if escolha.lower() in materia.lower():
                    print(f"✅ Disciplina encontrada: {materia}")
                    return materia
            
            print("❌ Disciplina não encontrada. Tente novamente.")
            
        except KeyboardInterrupt:
            print("\n\n🛑 Operação cancelada pelo usuário.")
            sys.exit(0)
        except Exception as e:
            print(f"❌ Erro: {e}")

def exibir_resultado_detalhado(resultado: Dict[str, Any]) -> None:
    """
    Exibe resultado da execução de forma formatada e detalhada.
    
    Args:
        resultado: Resultado da execução
    """
    print(f"\n{'='*70}")
    
    if resultado["sucesso"]:
        print("🎉 QUESTÃO GERADA COM SUCESSO!")
    else:
        print("❌ ERRO NA GERAÇÃO DA QUESTÃO")
    
    print(f"{'='*70}")
    
    # Status e timing
    print(f"📊 Status: {resultado['status']}")
    print(f"⏱️  Tempo de execução: {resultado['tempo_execucao']:.2f}s")
    
    # Mensagem se houver
    if resultado.get("mensagem"):
        print(f"💬 Mensagem: {resultado['mensagem']}")
    
    # Informações da questão se gerada
    if resultado["questao"]:
        questao = resultado["questao"]
        print(f"\n📝 QUESTÃO GERADA:")
        print(f"   Disciplina: {getattr(questao, 'disciplina', 'N/A')}")
        
        if hasattr(questao, 'get_summary'):
            print(f"   {questao.get_summary()}")
        else:
            # Exibir informações básicas se get_summary não estiver disponível
            print(f"   ID: {getattr(questao, 'id_questao', 'N/A')}")
            if hasattr(questao, 'perguntas'):
                print(f"   Perguntas: {len(questao.perguntas)}")
    
    # Arquivo salvo
    if resultado.get("arquivo_salvo"):
        print(f"💾 Arquivo salvo: {resultado['arquivo_salvo']}")
    
    # Metadados
    if resultado.get("metadata"):
        meta = resultado["metadata"]
        print(f"\n📈 METADADOS:")
        if meta.get("flow_id"):
            print(f"   Flow ID: {meta['flow_id']}")
        if meta.get("tokens_utilizados"):
            print(f"   Tokens utilizados: {meta['tokens_utilizados']}")
        if meta.get("taxa_sucesso") is not None:
            print(f"   Taxa de sucesso: {meta['taxa_sucesso']:.1%}")
    
    # Informações de erro específicas
    if not resultado["sucesso"]:
        if resultado.get("error_type") == "llm_error":
            print(f"\n🔧 SUGESTÕES PARA ERRO DE LLM:")
            print(f"   - Verifique se OPENAI_API_KEY está configurada")
            print(f"   - Confirme que há créditos na conta OpenAI")
            print(f"   - Tente novamente em alguns minutos")

def exibir_ajuda_sistema() -> None:
    """Exibe ajuda completa do sistema."""
    print("""
            📖 SISTEMA DE GERAÇÃO DE QUESTÕES JURÍDICAS
            Versão com Nova Estrutura FlowInput/FlowOutput

            🎯 USO:
                python run.py [comando] [parâmetros]

            📋 COMANDOS:
                (nenhum)    - Modo interativo
                test        - Teste rápido do sistema  
                batch       - Processamento em lote (5 disciplinas)
                deps        - Verificar dependências
                help        - Esta ajuda

            🔧 EXEMPLOS:
                python run.py                           # Modo interativo
                python run.py test                      # Teste rápido
                python run.py "Direito Civil"           # Disciplina específica
                python run.py batch                     # Processar lote

            📁 ESTRUTURA DE ARQUIVOS:
                .env                    - Configuração de API keys
                outputs/               - Questões geradas
                logs/                  - Logs de execução
                tests/                 - Testes automatizados

            ⚙️  CONFIGURAÇÃO:
                Certifique-se de ter OPENAI_API_KEY configurada no .env
                
            🆘 ERROS COMUNS:
                "function_calling_llm" - Problema na configuração do LLM
                "API key not found"    - OPENAI_API_KEY não configurada
                "Rate limit"           - Limite de taxa da API atingido

            Para mais informações, consulte a documentação do projeto.
            """)

# ===================================================================================================== #
#                                          PONTO DE ENTRADA                                            #
# ===================================================================================================== #

async def main_async():
    """Função principal assíncrona."""
    try:
        if len(sys.argv) > 1:
            comando = sys.argv[1].lower()
            
            if comando in ["help", "-h", "--help"]:
                exibir_ajuda_sistema()
                return
                
            elif comando == "test":
                sucesso = await executar_teste_sistema()
                sys.exit(0 if sucesso else 1)
                
            elif comando == "batch":
                from .constants import MATERIAS_OPCOES
                stats = await executar_lote_disciplinas(MATERIAS_OPCOES[:5])
                print(f"\n📊 Estatísticas do lote:")
                print(f"   Taxa de sucesso: {stats['taxa_sucesso']:.1%}")
                print(f"   Tempo médio: {stats['tempo_medio']:.2f}s")
                return
                
            elif comando == "deps":
                verificar_ambiente()
                return
                
            else:
                # Tratar como disciplina específica
                disciplina = " ".join(sys.argv[1:])
                resultado = await executar_questao_simples(disciplina)
                exibir_resultado_detalhado(resultado)
                sys.exit(0 if resultado["sucesso"] else 1)
        
        else:
            # Modo interativo
            env_check = verificar_ambiente()
            if not env_check["dependencias_ok"]:
                print("❌ Ambiente não está configurado corretamente.")
                print("Execute: python run.py deps")
                sys.exit(1)
            
            disciplina = solicitar_disciplina_interativo()
            resultado = await executar_questao_simples(disciplina)
            exibir_resultado_detalhado(resultado)
            
            sys.exit(0 if resultado["sucesso"] else 1)
    
    except KeyboardInterrupt:
        print("\n\n🛑 Execução interrompida pelo usuário.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ Erro crítico: {e}")
        sys.exit(1)

def main():
    """Ponto de entrada principal do script."""
    asyncio.run(main_async())

if __name__ == "__main__":
    main() 