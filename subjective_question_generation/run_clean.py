#!/usr/bin/env python3
"""
Script principal limpo para execução do sistema de geração de questões jurídicas.

Este script evita conflitos de módulos e fornece uma interface simples.
"""

import sys
import os
import asyncio
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

# Configurar path para imports
project_root = Path(__file__).parent
src_dir = project_root / "src"
sys.path.insert(0, str(src_dir))

# Configurar logging após path
import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("run")

class Config:
    """Configurações do sistema."""
    
    DEFAULT_SETTINGS = {
        "numero_perguntas": 2,
        "nivel_complexidade": "intermediário", 
        "environment": "prod"
    }
    
    LLM_ERROR_PATTERNS = [
        "function_calling_llm",
        "NoneType.*llm", 
        "API key not found",
        "Rate limit exceeded",
        "Connection timeout"
    ]

def verificar_ambiente() -> Dict[str, Any]:
    """Verifica configuração do ambiente."""
    logger.info("🔍 Verificando ambiente...")
    
    resultado = {"dependencias_ok": True, "problemas": []}
    
    # Verificar dependências
    for dep in ["crewai", "pydantic", "fastapi"]:
        try:
            __import__(dep)
        except ImportError:
            resultado["dependencias_ok"] = False
            resultado["problemas"].append(f"Dependência faltando: {dep}")
    
    # Verificar API key
    if not os.getenv("OPENAI_API_KEY"):
        resultado["problemas"].append("OPENAI_API_KEY não configurada")
    
    if resultado["problemas"]:
        for problema in resultado["problemas"]:
            logger.warning(f"  ⚠️ {problema}")
    else:
        logger.info("✅ Ambiente OK")
    
    return resultado

def is_llm_error(error_msg: str) -> bool:
    """Detecta se é erro de LLM."""
    import re
    for pattern in Config.LLM_ERROR_PATTERNS:
        if re.search(pattern, str(error_msg), re.IGNORECASE):
            return True
    return False

async def executar_questao(disciplina: str, **kwargs) -> Dict[str, Any]:
    """Executa geração de questão."""
    logger.info(f"🚀 Iniciando geração: {disciplina}")
    
    try:
        # Imports locais para evitar conflitos
        from src.subjective_question_generation.models.flow_models import FlowInput
        from src.subjective_question_generation.models.base import TipoQuestao
        from src.subjective_question_generation.main import executar_fluxo_principal
        
        # Criar entrada
        flow_input = FlowInput(
            disciplina=disciplina,
            tipo_questao=kwargs.get("tipo_questao", TipoQuestao.PADRAO),
            tipo_peca=kwargs.get("tipo_peca"),
            numero_perguntas=kwargs.get("numero_perguntas", Config.DEFAULT_SETTINGS["numero_perguntas"]),
            nivel_complexidade=kwargs.get("nivel_complexidade", Config.DEFAULT_SETTINGS["nivel_complexidade"]),
            environment=kwargs.get("environment", Config.DEFAULT_SETTINGS["environment"])
        )
        
        logger.info(f"📋 Config: {flow_input.tipo_questao.value}, {flow_input.numero_perguntas} perguntas")
        
        # Executar
        start_time = datetime.now()
        resultado = await executar_fluxo_principal(flow_input)
        execution_time = (datetime.now() - start_time).total_seconds()
        
        return {
            "status": resultado.status,
            "sucesso": resultado.status == "success",
            "questao": resultado.questao,
            "mensagem": resultado.mensagem,
            "arquivo_salvo": getattr(resultado, 'arquivo_salvo', None),
            "tempo_execucao": execution_time,
            "metadata": {
                "flow_id": resultado.flow_metadata.flow_id if resultado.flow_metadata else None,
                "tokens": resultado.flow_metadata.total_tokens_used if resultado.flow_metadata else 0
            }
        }
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"❌ Erro: {error_msg}")
        
        return {
            "status": "error",
            "sucesso": False,
            "questao": None,
            "mensagem": error_msg,
            "error_type": "llm_error" if is_llm_error(error_msg) else "system_error",
            "tempo_execucao": 0,
            "metadata": {}
        }

def solicitar_disciplina() -> str:
    """Solicita disciplina interativamente."""
    try:
        from src.subjective_question_generation.constants import MATERIAS_OPCOES
    except ImportError:
        logger.error("❌ Erro ao carregar matérias")
        return "Direito Constitucional"
    
    print("\n" + "="*60)
    print("   GERADOR DE QUESTÕES JURÍDICAS")
    print("="*60)
    print("\n📚 Disciplinas disponíveis:")
    
    for i, materia in enumerate(MATERIAS_OPCOES, 1):
        print(f"  {i:2d}. {materia}")
    
    while True:
        try:
            escolha = input(f"\n🎯 Escolha (1-{len(MATERIAS_OPCOES)}) ou digite o nome: ").strip()
            
            if escolha.isdigit():
                index = int(escolha) - 1
                if 0 <= index < len(MATERIAS_OPCOES):
                    disciplina = MATERIAS_OPCOES[index]
                    print(f"✅ Selecionado: {disciplina}")
                    return disciplina
            
            # Busca por nome
            for materia in MATERIAS_OPCOES:
                if escolha.lower() in materia.lower():
                    print(f"✅ Encontrado: {materia}")
                    return materia
            
            print("❌ Não encontrado. Tente novamente.")
            
        except KeyboardInterrupt:
            print("\n\n🛑 Cancelado pelo usuário.")
            sys.exit(0)

def exibir_resultado(resultado: Dict[str, Any]) -> None:
    """Exibe resultado formatado."""
    print(f"\n{'='*70}")
    
    if resultado["sucesso"]:
        print("🎉 QUESTÃO GERADA COM SUCESSO!")
    else:
        print("❌ ERRO NA GERAÇÃO")
    
    print(f"{'='*70}")
    
    print(f"📊 Status: {resultado['status']}")
    print(f"⏱️  Tempo: {resultado['tempo_execucao']:.2f}s")
    
    if resultado.get("mensagem"):
        print(f"💬 Mensagem: {resultado['mensagem']}")
    
    if resultado["questao"]:
        questao = resultado["questao"]
        print(f"\n📝 QUESTÃO GERADA:")
        print(f"   Disciplina: {getattr(questao, 'disciplina', 'N/A')}")
        
        if hasattr(questao, 'get_summary'):
            print(f"   {questao.get_summary()}")
        else:
            print(f"   ID: {getattr(questao, 'id_questao', 'N/A')}")
            if hasattr(questao, 'perguntas'):
                print(f"   Perguntas: {len(questao.perguntas)}")
    
    if resultado.get("arquivo_salvo"):
        print(f"💾 Arquivo: {resultado['arquivo_salvo']}")
    
    if resultado.get("metadata"):
        meta = resultado["metadata"]
        print(f"\n📈 METADADOS:")
        if meta.get("flow_id"):
            print(f"   Flow ID: {meta['flow_id']}")
        if meta.get("tokens"):
            print(f"   Tokens: {meta['tokens']}")
    
    # Sugestões para erros de LLM
    if not resultado["sucesso"] and resultado.get("error_type") == "llm_error":
        print(f"\n🔧 SUGESTÕES PARA ERRO DE LLM:")
        print(f"   - Verifique OPENAI_API_KEY no .env")
        print(f"   - Confirme créditos na conta OpenAI")
        print(f"   - Tente novamente em alguns minutos")

async def main_async():
    """Função principal assíncrona."""
    try:
        if len(sys.argv) > 1:
            comando = sys.argv[1].lower()
            
            if comando in ["help", "-h", "--help"]:
                print("""
                        📖 SISTEMA DE GERAÇÃO DE QUESTÕES JURÍDICAS

                        🎯 USO: python run_clean.py [comando]

                        📋 COMANDOS:
                            (nenhum)    - Modo interativo
                            test        - Teste rápido
                            deps        - Verificar dependências
                            help        - Esta ajuda

                        🔧 EXEMPLOS:
                            python run_clean.py                    # Modo interativo
                            python run_clean.py test              # Teste rápido
                            python run_clean.py "Direito Civil"   # Disciplina específica

                        🆘 ERROS COMUNS:
                            "function_calling_llm" - Problema na configuração do LLM
                            "API key not found"    - OPENAI_API_KEY não configurada
                        """)
                return
                
            elif comando == "test":
                env_check = verificar_ambiente()
                if not env_check["dependencias_ok"]:
                    logger.error("❌ Dependências não atendidas")
                    sys.exit(1)
                
                resultado = await executar_questao("Direito Constitucional", environment="test")
                
                if resultado["sucesso"]:
                    logger.info("✅ Teste passou!")
                    sys.exit(0)
                else:
                    logger.error(f"❌ Teste falhou: {resultado['mensagem']}")
                    if resultado.get("error_type") == "llm_error":
                        logger.error("   Tipo: Erro de LLM")
                    sys.exit(1)
                
            elif comando == "deps":
                verificar_ambiente()
                return
                
            else:
                # Disciplina específica
                disciplina = " ".join(sys.argv[1:])
                resultado = await executar_questao(disciplina)
                exibir_resultado(resultado)
                sys.exit(0 if resultado["sucesso"] else 1)
        
        else:
            # Modo interativo
            env_check = verificar_ambiente()
            if not env_check["dependencias_ok"]:
                print("❌ Ambiente não configurado. Execute: python run_clean.py deps")
                sys.exit(1)
            
            disciplina = solicitar_disciplina()
            resultado = await executar_questao(disciplina)
            exibir_resultado(resultado)
            
            sys.exit(0 if resultado["sucesso"] else 1)
    
    except KeyboardInterrupt:
        print("\n\n🛑 Interrompido pelo usuário.")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ Erro crítico: {e}")
        sys.exit(1)

def main():
    """Ponto de entrada principal."""
    asyncio.run(main_async())

if __name__ == "__main__":
    main() 