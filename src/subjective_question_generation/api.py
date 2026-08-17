#!/usr/bin/env python
"""
API  para o gerador de questões jurídicas.

Este módulo fornece uma API que usa EXATAMENTE o mesmo
processo que run.py para garantir correspondência total.

VERSÃO  FASE 3: Interface API com run.py
"""

import logging
import os
import time
from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException, Response, status
from pydantic import BaseModel, Field

from .flow_executor import run_flow_async
from .models.schemas import TipoPeca, TipoQuestao
from .utils.constants import MATERIAS, MATERIAS_OPCOES

# Configurar logging específico para API
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
api_logger = logging.getLogger("api")

app = FastAPI(
    title="API de Geração de Questões Subjetivas",
    description="API RESTful para geração de questões jurídicas subjetivas",
    version="1.0",
)

# Todo acesso a modelo passa pelo OpenRouter — geração E embeddings. A
# OPENAI_API_KEY saiu daqui junto com a última chamada direta a api.openai.com.
REQUIRED_ENVIRONMENT_VARIABLES = (
    "OPENROUTER_API_KEY",
    "SERPER_API_KEY",
    "SUPABASE_URL",
    "SUPABASE_KEY",
)

# Armazenamento de tarefas em background
tarefas_em_andamento = {}

# ===================================================================================================== #
#                                       MODELOS DE ENTRADA                                             #
# ===================================================================================================== #


class PayloadEntrada(BaseModel):
    """
    Payload de entrada para a API.
    """

    disciplina: str = Field(
        default="Direito Civil", description="Disciplina jurídica para a questão"
    )
    tipo_questao: TipoQuestao = Field(
        default=TipoQuestao.PADRAO, description="Tipo da questão a ser gerada"
    )
    tipo_peca: Optional[TipoPeca] = Field(
        default=None,
        description="Tipo de peça processual (apenas para questões tipo PECA)",
    )


class RespostaAPI(BaseModel):
    """Modelo de resposta da API."""

    status: str = Field(description="Status da execução")
    mensagem: str = Field(description="Mensagem descritiva")
    questao: Optional[Dict[str, Any]] = Field(description="Questão gerada (se sucesso)")
    tempo_execucao: float = Field(description="Tempo de execução em segundos")
    arquivo_salvo: Optional[str] = Field(description="Caminho do arquivo salvo")
    task_id: Optional[str] = Field(description="ID da tarefa (para execução async)")
    metadata: Dict[str, Any] = Field(description="Metadados da execução")


# ===================================================================================================== #
#                                      ENDPOINTS                                            #
# ===================================================================================================== #


@app.post("/gerar-questao", response_model=RespostaAPI)
async def gerar_questao(payload: PayloadEntrada):
    """
    Gera questão jurídica usando EXATAMENTE o mesmo processo que run.py.

    Esta função garante correspondência TOTAL entre API e execução local.

    Args:
        payload: Dados de entrada padronizados

    Returns:
        RespostaAPI: Resultado estruturado da execução
    """
    api_logger.info("📡 RECEBIDA REQUISIÇÃO VIA API")
    api_logger.info(f"📚 Disciplina: {payload.disciplina}")
    api_logger.info(f"📋 Tipo: {payload.tipo_questao.value}")

    try:
        # Validação adicional para PEÇA
        if payload.tipo_questao == TipoQuestao.PECA and not payload.tipo_peca:
            raise HTTPException(
                status_code=400,
                detail="tipo_peca é obrigatório quando tipo_questao é 'peca'",
            )

        # Converter payload para dict (mesmo formato do run.py)
        payload_dict = {
            "disciplina": payload.disciplina,
            "tipo_questao": payload.tipo_questao,
            "tipo_peca": payload.tipo_peca,
        }

        # Executar usando EXATAMENTE a mesma função que run.py
        api_logger.info("🔗 Executando via run_flow (função unificada)...")
        start_time = time.time()

        resultado = await run_flow_async(payload_dict)

        execution_time = time.time() - start_time

        # ✅ CORREÇÃO: run_flow_async retorna dict, não objeto FlowResult
        # Converter dict resultado para RespostaAPI (mesmo formato)
        resposta = RespostaAPI(
            status=resultado.get("status", "error"),
            mensagem=resultado.get("mensagem", "Erro desconhecido"),
            questao=resultado.get("questao_gerada", None),
            tempo_execucao=execution_time,
            arquivo_salvo=resultado.get("arquivo_salvo", None),
            task_id=None,
            metadata={
                "total_duration": execution_time,
                "timestamp": datetime.now().isoformat(),
                "source": "api.py",
                "payload_original": payload_dict,
                "flow_metadata": resultado.get("flow_metadata", {}),
            },
        )

        api_logger.info(f"✅ REQUISIÇÃO API COMPLETA EM {execution_time:.2f}s")
        api_logger.info(f"📋 Status: {resultado.get('status', 'unknown')}")

        return resposta

    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"Erro na API: {e!s}"
        api_logger.error(error_msg)

        return RespostaAPI(
            status="error",
            mensagem=error_msg,
            questao=None,
            tempo_execucao=time.time() - start_time if "start_time" in locals() else 0,
            arquivo_salvo=None,
            task_id=None,
            metadata={
                "timestamp": datetime.now().isoformat(),
                "source": "api.py",
                "error": str(e),
            },
        )


@app.post("/gerar-questao-async", response_model=Dict[str, str])
async def gerar_questao_async(
    payload: PayloadEntrada, background_tasks: BackgroundTasks
):
    """
    Gera questão de forma assíncrona usando interface.

    Args:
        payload: Dados de entrada padronizados
        background_tasks: Gerenciador de tarefas em background

    Returns:
        Dict com task_id para acompanhamento
    """
    api_logger.info("📡 RECEBIDA REQUISIÇÃO ASYNC VIA API")

    # Gerar ID único para a tarefa
    task_id = f"task_{int(time.time() * 1000)}"

    # Inicializar status da tarefa
    tarefas_em_andamento[task_id] = {
        "status": "iniciando",
        "timestamp_inicio": datetime.now().isoformat(),
        "payload": payload.model_dump(),
    }

    # Adicionar tarefa ao background
    background_tasks.add_task(executar_tarefa_background, task_id, payload)

    api_logger.info(f"📋 Tarefa {task_id} adicionada ao background")

    return {
        "task_id": task_id,
        "mensagem": "Tarefa iniciada. Use /status/{task_id} para acompanhar o progresso.",
        "status": "aceita",
    }


@app.get("/status/{task_id}")
async def verificar_status_tarefa(task_id: str):
    """
    Verifica o status de uma tarefa assíncrona.

    Args:
        task_id: ID da tarefa

    Returns:
        Status atual da tarefa
    """
    if task_id not in tarefas_em_andamento:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")

    return tarefas_em_andamento[task_id]


# ===================================================================================================== #
#                                     FUNÇÕES AUXILIARES                                               #
# ===================================================================================================== #


async def executar_tarefa_background(task_id: str, payload: PayloadEntrada):
    """
    Executa tarefa em background usando interface.

    Args:
        task_id: ID da tarefa
        payload: Dados de entrada
    """
    try:
        # Atualizar status
        tarefas_em_andamento[task_id]["status"] = "executando"
        tarefas_em_andamento[task_id]["timestamp_inicio_execucao"] = (
            datetime.now().isoformat()
        )

        # Converter para dict
        payload_dict = {
            "disciplina": payload.disciplina,
            "tipo_questao": payload.tipo_questao,
            "tipo_peca": payload.tipo_peca,
        }

        # Executar usando run_flow (função unificada)
        resultado = await run_flow_async(payload_dict)

        # ✅ CORREÇÃO: resultado é dict, não objeto FlowResult
        # Update the task using the actual flow outcome.
        flow_status = resultado.get("status", "error")
        flow_succeeded = flow_status == "success"
        message = resultado.get("mensagem", "Erro desconhecido")

        tarefas_em_andamento[task_id].update(
            {
                "status": "concluida" if flow_succeeded else "erro",
                "timestamp_conclusao": datetime.now().isoformat(),
                "resultado": {
                    "status": flow_status,
                    "mensagem": message,
                    "questao": resultado.get("questao_gerada", None),
                    "arquivo_salvo": resultado.get("arquivo_salvo", None),
                },
            }
        )

        if flow_succeeded:
            api_logger.info(f"✅ Tarefa {task_id} concluída com sucesso")
        else:
            tarefas_em_andamento[task_id]["erro"] = message
            api_logger.error(f"❌ Tarefa {task_id} concluída com erro: {message}")

    except Exception as e:
        # Atualizar com erro
        tarefas_em_andamento[task_id].update(
            {
                "status": "erro",
                "timestamp_erro": datetime.now().isoformat(),
                "erro": str(e),
            }
        )

        api_logger.error(f"❌ Erro na tarefa {task_id}: {e}")


# ===================================================================================================== #
#                                    ENDPOINTS INFORMATIVOS                                            #
# ===================================================================================================== #


@app.get("/")
async def root():
    """Endpoint raiz com informações da API."""
    return {
        "nome": "API de Geração de Questões Jurídicas",
        "versao": "2.3",
        "descricao": "API  com correspondência total entre execução local e API",
        "correspondencia": "run.py ↔️ api.py",
        "endpoints": {
            "gerar_questao": "/gerar-questao",
            "gerar_questao_async": "/gerar-questao-async",
            "verificar_status": "/status/{task_id}",
            "disciplinas": "/disciplinas",
            "health": "/health",
            "readiness": "/ready",
        },
        "documentacao": "/docs",
    }


@app.get("/health")
async def health_check():
    """Return process liveness without calling external dependencies."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "interface": "funcional",
    }


@app.get("/ready")
async def readiness_check(response: Response):
    """Return whether the service has the configuration required for traffic."""
    missing_variables = [
        variable
        for variable in REQUIRED_ENVIRONMENT_VARIABLES
        if not os.getenv(variable)
    ]

    if missing_variables:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "unready",
            "timestamp": datetime.now().isoformat(),
            "missing_environment_variables": missing_variables,
        }

    return {
        "status": "ready",
        "timestamp": datetime.now().isoformat(),
        "revision": os.getenv("APP_REVISION", "unknown"),
    }


@app.get("/disciplinas")
async def listar_disciplinas():
    """Lista disciplinas disponíveis."""
    return {
        "disciplinas_disponiveis": MATERIAS_OPCOES,
        "total": len(MATERIAS_OPCOES),
        "mapeamento_ids": MATERIAS,
    }


@app.get("/teste-correspondencia")
async def testar_correspondencia_run_api():
    """
    Testa correspondência entre run.py e api.py.

    Returns:
        Resultado do teste de correspondência
    """
    api_logger.info("🧪 TESTANDO CORRESPONDÊNCIA RUN.PY vs API.PY")

    try:
        # Payload de teste
        payload_teste = {
            "disciplina": "Direito Constitucional",
            "tipo_questao": TipoQuestao.PADRAO,
        }

        # Executar via run_flow (função unificada)
        start_time = time.time()
        resultado = await run_flow_async(payload_teste)
        execution_time = time.time() - start_time

        # ✅ CORREÇÃO: resultado é dict, não objeto FlowResult
        # Verificar resultado
        sucesso = (
            resultado.get("status") == "success"
            and resultado.get("questao_gerada") is not None
        )

        return {
            "correspondencia": "OK" if sucesso else "PROBLEMA",
            "detalhes": {
                "status_execucao": resultado.get("status", "unknown"),
                "questao_gerada": resultado.get("questao_gerada") is not None,
                "tempo_execucao": execution_time,
                "interface": "funcional",
            },
            "timestamp": datetime.now().isoformat(),
        }

    except Exception as e:
        api_logger.error(f"❌ Erro no teste de correspondência: {e}")
        return {
            "correspondencia": "ERRO",
            "erro": str(e),
            "timestamp": datetime.now().isoformat(),
        }


# ===================================================================================================== #
#                                    FUNÇÃO DE INICIALIZAÇÃO                                           #
# ===================================================================================================== #


def iniciar_api(host: str = "0.0.0.0", port: int = 8000):
    """
    Inicia a API.

    Args:
        host: Host para bind
        port: Porta para escutar
    """
    import uvicorn

    api_logger.info("🚀 INICIANDO API")
    api_logger.info("🔗 Correspondência: run.py ↔️ api.py")
    api_logger.info(f"🌐 Endereço: http://{host}:{port}")
    api_logger.info(f"📚 Docs: http://{host}:{port}/docs")

    uvicorn.run(app, host=host, port=port)


# ===================================================================================================== #
#                                    EXEMPLO DE USO                                                    #
# ===================================================================================================== #

if __name__ == "__main__":
    # Exemplo de uso
    # import asyncio
    # from pprint import pprint

    # print("🔗 EXEMPLO DE USO DA INTERFACE")
    # print("="*50)

    # # Criar payload exemplo (mesmo usado em run.py)
    # payload_exemplo = {
    #     "disciplina": "Direito Constitucional",
    #     "tipo_questao": TipoQuestao.PARECER,
    # }

    # async def exemplo():
    #     print(f"📋 Testando interface...")
    #     print(f"   Disciplina: {payload_exemplo['disciplina']}")
    #     print(f"   Tipo: {payload_exemplo['tipo_questao'].value}")

    #     try:
    #         # Usar EXATAMENTE a mesma função que run.py
    #         flow_manager = FlowManager()
    #         resultado = flow_manager.executar_fluxo(payload_exemplo)

    #         print(f"\n✅ RESULTADO:")
    #         print(f"   Status: {resultado.status}")
    #         print(f"   Mensagem: {resultado.mensagem}")

    #         if resultado.questao:
    #             print(f"   Questão ID: {resultado.questao.id_questao}")

    #         print(f"\n🎯 CORRESPONDÊNCIA GARANTIDA: run.py ↔️ api")

    #     except Exception as e:
    #         print(f"❌ Erro: {e}")

    # # Executar exemplo
    # asyncio.run(exemplo())

    print("\n🚀 Iniciando API...")
    iniciar_api()
