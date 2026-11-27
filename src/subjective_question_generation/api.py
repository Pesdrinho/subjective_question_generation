#!/usr/bin/env python
"""
API  para o gerador de questões jurídicas.

Este módulo fornece uma API que usa EXATAMENTE o mesmo
processo que run.py para garantir correspondência total.

VERSÃO  FASE 3: Interface API com run.py
"""

import json
import logging
import os
import time
from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import (
    BackgroundTasks,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from pydantic import BaseModel, Field, ValidationError

from .flow_executor import run_flow_async
from .models.schemas import QuestaoJuridica, TipoPeca, TipoQuestao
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
#                                     CORREÇÃO DE RESPOSTAS                                            #
# ===================================================================================================== #

# Correções assíncronas em andamento. Mesmo modelo de `tarefas_em_andamento`:
# em memória, por processo. O resultado final também vai para o volume
# (`outputs/correcoes/`), e é de lá que `GET /correcoes/{id}` lê depois.
correcoes_em_andamento: Dict[str, Dict[str, Any]] = {}


async def _preparar_correcao(
    id_questao: str,
    arquivo: Optional[UploadFile],
    texto_resposta: Optional[str],
    questao_json: Optional[str],
):
    """
    Resolve a questão e extrai a resposta. Erros de entrada viram HTTP 4xx aqui,
    antes de qualquer chamada paga ao modelo.
    """
    from .grading.extracao import ErroExtracao, extrair_resposta, max_bytes_arquivo
    from .grading.repositorio import obter_questao

    questao: Optional[QuestaoJuridica] = None
    origem = "repositorio"

    if questao_json and questao_json.strip():
        try:
            bruto = json.loads(questao_json)
            # Aceita tanto a questão pura quanto o JSON inteiro de /gerar-questao
            # ou de outputs/ — quem testa cola o que tem na mão.
            if isinstance(bruto, dict):
                bruto = bruto.get("questao_juridica") or bruto.get("questao") or bruto
            questao = QuestaoJuridica.model_validate(bruto)
            origem = "payload"
        except (json.JSONDecodeError, ValidationError) as e:
            raise HTTPException(
                status_code=422, detail=f"questao_json inválido: {str(e)[:500]}"
            ) from e
        if id_questao and questao.id_questao != id_questao:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"id_questao ({id_questao}) não corresponde ao id dentro de "
                    f"questao_json ({questao.id_questao})"
                ),
            )
    else:
        try:
            questao = obter_questao(id_questao)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        if questao is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    f"Questão {id_questao} não encontrada. Questões geradas antes desta "
                    "versão podem não estar indexadas: envie o JSON da questão em "
                    "questao_json."
                ),
            )

    conteudo: Optional[bytes] = None
    nome_arquivo: Optional[str] = None
    content_type: Optional[str] = None
    if arquivo is not None and (arquivo.filename or "").strip():
        # Lê só até o limite + 1 byte: o suficiente para a extração recusar com
        # 413, sem trazer para a memória um upload arbitrariamente grande.
        conteudo = await arquivo.read(max_bytes_arquivo() + 1)
        nome_arquivo = arquivo.filename
        content_type = arquivo.content_type

    try:
        resposta = extrair_resposta(
            conteudo,
            nome_arquivo,
            content_type,
            texto=texto_resposta if texto_resposta and texto_resposta.strip() else None,
        )
    except ErroExtracao as e:
        raise HTTPException(status_code=getattr(e, "status_code", 400), detail=str(e)) from e

    return questao, resposta, origem


_DESCRICAO_ARQUIVO = (
    "Resposta do aluno: .txt (preferencial), .pdf ou .docx. Alternativa: texto_resposta."
)
_DESCRICAO_QUESTAO_JSON = (
    "Opcional. JSON da questão (o objeto `questao` devolvido por /gerar-questao, ou o "
    "arquivo de outputs/). Use quando a questão não estiver indexada no servidor."
)


@app.post("/corrigir-questao", tags=["correção"])
async def corrigir_questao(
    id_questao: str = Form(..., description="ID da questão respondida (id_questao)"),
    arquivo: Optional[UploadFile] = File(None, description=_DESCRICAO_ARQUIVO),
    texto_resposta: Optional[str] = Form(None, description="Resposta como texto puro"),
    questao_json: Optional[str] = Form(None, description=_DESCRICAO_QUESTAO_JSON),
    verificar_vigencia: bool = Form(
        True, description="Apura no Senado a vigência das normas citadas pelo aluno"
    ),
):
    """
    Corrige a resposta do aluno contra o espelho da questão.

    Busca a questão pelo `id_questao`, avalia a resposta quesito a quesito
    (fixos e específicos) e devolve, para cada um, o conceito, a justificativa
    e os apontamentos — com a linha e o trecho da resposta, o trecho do espelho
    que o confronta e o que deveria ter sido escrito. A nota é calculada por
    código a partir dos conceitos.

    Leva de 30 s a 2 min, conforme a quantidade de quesitos. Para não segurar a
    conexão, use `/corrigir-questao-async`.
    """
    from .grading.grader import corrigir_resposta

    questao, resposta, origem = await _preparar_correcao(
        id_questao, arquivo, texto_resposta, questao_json
    )
    api_logger.info(
        f"📝 Correção solicitada · questão {questao.id_questao} · "
        f"{resposta.formato.value} · {resposta.total_palavras} palavras"
    )
    resultado = await corrigir_resposta(
        questao, resposta, origem_questao=origem, verificar_vigencia=verificar_vigencia
    )
    return resultado.model_dump(mode="json")


@app.post("/corrigir-questao-async", tags=["correção"])
async def corrigir_questao_async(
    background_tasks: BackgroundTasks,
    id_questao: str = Form(..., description="ID da questão respondida (id_questao)"),
    arquivo: Optional[UploadFile] = File(None, description=_DESCRICAO_ARQUIVO),
    texto_resposta: Optional[str] = Form(None, description="Resposta como texto puro"),
    questao_json: Optional[str] = Form(None, description=_DESCRICAO_QUESTAO_JSON),
    verificar_vigencia: bool = Form(True),
):
    """
    Igual a `/corrigir-questao`, mas devolve na hora um `task_id`.

    Acompanhe em `GET /correcoes/status/{task_id}`. A validação da entrada
    (questão existente, arquivo legível) acontece ANTES de aceitar a tarefa, para
    o erro voltar na mesma requisição.
    """
    from .grading.grader import corrigir_resposta

    questao, resposta, origem = await _preparar_correcao(
        id_questao, arquivo, texto_resposta, questao_json
    )
    task_id = f"corr_task_{int(time.time() * 1000)}"
    correcoes_em_andamento[task_id] = {
        "status": "executando",
        "id_questao": questao.id_questao,
        "timestamp_inicio": datetime.now().isoformat(),
    }

    async def _executar() -> None:
        try:
            resultado = await corrigir_resposta(
                questao, resposta, origem_questao=origem, verificar_vigencia=verificar_vigencia
            )
            correcoes_em_andamento[task_id].update(
                {
                    "status": "concluida" if resultado.status != "error" else "erro",
                    "timestamp_conclusao": datetime.now().isoformat(),
                    "id_correcao": resultado.id_correcao,
                    "resultado": resultado.model_dump(mode="json"),
                }
            )
        except Exception as e:
            api_logger.error(f"❌ Correção {task_id} falhou: {e}")
            correcoes_em_andamento[task_id].update(
                {"status": "erro", "erro": str(e), "timestamp_erro": datetime.now().isoformat()}
            )

    background_tasks.add_task(_executar)
    return {
        "task_id": task_id,
        "status": "aceita",
        "mensagem": "Correção iniciada. Acompanhe em /correcoes/status/{task_id}.",
    }


@app.get("/correcoes/status/{task_id}", tags=["correção"])
async def status_correcao(task_id: str):
    """Status de uma correção assíncrona."""
    if task_id not in correcoes_em_andamento:
        raise HTTPException(status_code=404, detail="Tarefa de correção não encontrada")
    return correcoes_em_andamento[task_id]


@app.get("/correcoes/{id_correcao}", tags=["correção"])
async def obter_correcao_salva(id_correcao: str):
    """Correção já concluída, lida do volume persistente."""
    from .grading.grader import obter_correcao

    try:
        dados = obter_correcao(id_correcao)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    if dados is None:
        raise HTTPException(status_code=404, detail="Correção não encontrada")
    return dados


@app.get("/questoes", tags=["correção"])
async def listar_questoes_geradas(
    limite: int = Query(20, ge=1, le=200),
    disciplina: Optional[str] = Query(None),
    tipo_questao: Optional[str] = Query(None),
):
    """Questões geradas disponíveis para correção (mais recentes primeiro)."""
    from .grading.repositorio import listar_questoes

    itens = listar_questoes(limite=limite, disciplina=disciplina, tipo_questao=tipo_questao)
    return {"total": len(itens), "questoes": itens}


@app.get("/questoes/{id_questao}", tags=["correção"])
async def obter_questao_gerada(id_questao: str):
    """Questão completa (enunciado, espelho e quesitos) pelo id."""
    from .grading.repositorio import obter_questao

    try:
        questao = obter_questao(id_questao)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    if questao is None:
        raise HTTPException(status_code=404, detail="Questão não encontrada")
    return questao.model_dump(mode="json")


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
            "corrigir_questao": "/corrigir-questao",
            "corrigir_questao_async": "/corrigir-questao-async",
            "status_correcao": "/correcoes/status/{task_id}",
            "obter_correcao": "/correcoes/{id_correcao}",
            "listar_questoes": "/questoes",
            "obter_questao": "/questoes/{id_questao}",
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
    # O exemplo comentado que vivia aqui chamava `FlowManager.executar_fluxo` e
    # lia `resultado.mensagem` — uma classe que o StateGraph substituiu e um
    # campo que o `FlowResult` não tem. Exemplo que não roda mais engana mais do
    # que ajuda; o caminho vivo é `flow_executor.run_flow`.

    print("\n🚀 Iniciando API...")
    iniciar_api()
