"""
Ponto único de execução para todos os fluxos.
Esta é a ÚNICA função que deve ser usada para executar workflows.

CRÍTICO: Todos os arquivos (api.py, main.py, run.py) devem usar
APENAS a função run_flow() definida neste módulo.
"""

import asyncio
import time
from datetime import datetime
from typing import Any, Dict, Union

from .flow.questao_flow import arun_flow as questao_flow_arun_flow
from .flow_logging.json_logger import JSONFlowLogger
from .models.schemas import FlowInput, TipoPeca, TipoQuestao
from .utils.uso_tokens import medidor_atual


async def arun_flow(flow_input: Union[FlowInput, Dict[str, Any]]) -> Dict[str, Any]:
    """
    Ponto único de execução de fluxo — a forma assíncrona é a primitiva.

    TODOS os pontos de entrada (api.py, main.py, run.py) passam por aqui ou
    pela fachada síncrona `run_flow`.

    Assíncrona porque os clientes das fontes jurídicas oficiais são
    `httpx.AsyncClient`: um nó `async` no grafo obriga o LangGraph a `ainvoke`.

    Args:
        flow_input: FlowInput ou dict com parâmetros de entrada

    Returns:
        dict: Resultado padronizado da execução

    Examples:
        >>> # Via FlowInput
        >>> flow_input = FlowInput(disciplina="Direito Civil", tipo_questao=TipoQuestao.PADRAO)
        >>> resultado = run_flow(flow_input)

        >>> # Via dict
        >>> payload = {"disciplina": "Direito Penal", "tipo_questao": "parecer"}
        >>> resultado = run_flow(payload)
    """

    # Inicializar logger exclusivo para run_flow
    logger = JSONFlowLogger("run_flow")
    start_time = time.time()

    try:
        logger.log_step(
            "flow_start",
            "🚀 Iniciando execução via run_flow",
            {
                "input_type": type(flow_input).__name__,
                "input_data": flow_input
                if isinstance(flow_input, dict)
                else flow_input.model_dump(),
                "timestamp": datetime.now().isoformat(),
            },
        )

        # PADRONIZAÇÃO DE ENTRADA
        if isinstance(flow_input, dict):
            # Extrair parâmetros do dict
            disciplina = flow_input.get("disciplina", "Direito Civil")
            tipo_questao = flow_input.get("tipo_questao", "padrao")
            tipo_peca = flow_input.get("tipo_peca")

            logger.log_step(
                "input_conversion",
                "Dict extraído para parâmetros",
                {
                    "disciplina": disciplina,
                    "tipo_questao": tipo_questao,
                    "tipo_peca": tipo_peca,
                },
            )

        elif isinstance(flow_input, FlowInput):
            # Extrair parâmetros do FlowInput
            disciplina = flow_input.disciplina
            tipo_questao = (
                flow_input.tipo_questao.value
                if hasattr(flow_input.tipo_questao, "value")
                else str(flow_input.tipo_questao)
            )
            tipo_peca = (
                flow_input.tipo_peca.value
                if flow_input.tipo_peca and hasattr(flow_input.tipo_peca, "value")
                else str(flow_input.tipo_peca)
                if flow_input.tipo_peca
                else None
            )

            logger.log_step(
                "input_validation",
                "FlowInput extraído para parâmetros",
                {
                    "disciplina": disciplina,
                    "tipo_questao": tipo_questao,
                    "tipo_peca": tipo_peca,
                },
            )
        else:
            raise ValueError(
                f"Tipo de entrada inválido: {type(flow_input)}. Esperado FlowInput ou dict."
            )

        # EXECUÇÃO VIA NOVO FLUXO LANGGRAPH
        logger.log_step("questao_flow_start", "Executando via LangGraph questao_flow")

        questao_final = await questao_flow_arun_flow(
            disciplina=disciplina,
            tipo_questao=tipo_questao,
            tipo_peca=tipo_peca,
        )

        # PADRONIZAÇÃO DE SAÍDA
        tempo_execucao = time.time() - start_time

        # questao_flow_run_flow retorna FlowResult, não QuestaoJuridica diretamente
        # Precisamos extrair a questao_gerada (QuestaoJuridica) de dentro do FlowResult
        flow_result = questao_final  # FlowResult

        if flow_result.status == "error":
            raise Exception(flow_result.error_message or "Erro desconhecido no fluxo")

        questao_juridica = flow_result.questao_gerada  # QuestaoJuridica

        if questao_juridica is None:
            raise Exception("Questão não foi gerada pelo fluxo")

        # Serializar apenas a QuestaoJuridica (não o FlowResult inteiro)
        questao_dict = (
            questao_juridica.model_dump()
            if hasattr(questao_juridica, "model_dump")
            else questao_juridica.__dict__
        )

        resultado_padronizado = {
            "questao_gerada": questao_dict,
            "tempo_execucao": tempo_execucao,
            "status": "success",
            "mensagem": "Questão gerada com sucesso via LangGraph",
            "arquivo_salvo": flow_result.arquivo_salvo or "",
            "id_questao": getattr(questao_juridica, "id_questao", "N/A"),
            "disciplina": getattr(questao_juridica, "disciplina", disciplina),
            "tipo_questao": getattr(questao_juridica, "tipo_questao", tipo_questao),
            # Consumo por etapa. Este é o caminho que a API executa, então é
            # aqui que a medição precisa aparecer para o harness de baseline.
            "uso_tokens": flow_result.uso_tokens,
        }

        logger.log_step(
            "flow_complete",
            "✅ Execução completa via run_flow",
            {
                "status": "success",
                "tempo_execucao": tempo_execucao,
                "id_questao": resultado_padronizado["id_questao"],
                "disciplina": resultado_padronizado["disciplina"],
                "referencias_rag_count": len(questao_dict.get("referencias_rag") or []),
            },
        )

        return resultado_padronizado

    except Exception as e:
        tempo_execucao = time.time() - start_time

        logger.log_step(
            "flow_error",
            f"❌ Erro na execução via run_flow: {e!s}",
            {
                "error_type": type(e).__name__,
                "error_message": str(e),
                "tempo_execucao": tempo_execucao,
            },
            level="ERROR",
        )

        # Retornar resultado de erro padronizado
        # Uma execução que morreu no meio já consumiu token. Omitir isso
        # subestima o custo do lote — e o lote de baseline é caro em execuções,
        # não em dólares.
        medidor = medidor_atual()

        return {
            "questao_gerada": None,
            "tempo_execucao": tempo_execucao,
            "status": "error",
            "mensagem": f"Erro na execução: {e!s}",
            "arquivo_salvo": "",
            "id_questao": "ERROR",
            "disciplina": "N/A",
            "tipo_questao": "N/A",
            "uso_tokens": medidor.resumo() if medidor else None,
        }


def _dict_to_flow_input(data: Dict[str, Any]) -> FlowInput:
    """
    Converte dict para FlowInput com validação.

    Args:
        data: Dicionário com dados de entrada

    Returns:
        FlowInput validado
    """
    # Converter strings de enum para enums
    if "tipo_questao" in data and isinstance(data["tipo_questao"], str):
        data["tipo_questao"] = TipoQuestao(data["tipo_questao"])

    if "tipo_peca" in data and isinstance(data["tipo_peca"], str):
        data["tipo_peca"] = TipoPeca(data["tipo_peca"])

    # Criar FlowInput com validação Pydantic
    return FlowInput(**data)


async def run_flow_async(
    flow_input: Union[FlowInput, Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Nome histórico de `arun_flow`, mantido porque `api.py` o usa nos três
    endpoints.

    Antes despachava a execução síncrona para um `ThreadPoolExecutor`
    (`loop.run_in_executor`). Isso deixou de ser necessário quando o grafo
    passou a `ainvoke`: agora o await é direto, sem thread intermediária —
    e `asyncio.get_event_loop()` dentro de corrotina, que ali estava e é
    depreciado desde o Python 3.12, desapareceu junto.
    """
    return await arun_flow(flow_input)


def run_flow(flow_input: Union[FlowInput, Dict[str, Any]]) -> Dict[str, Any]:
    """
    Fachada síncrona, para pontos de entrada sem event loop (`main.py`,
    scripts, testes síncronos).

    **Inválida dentro de um event loop** — quem já está em contexto assíncrono
    deve aguardar `arun_flow`.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(arun_flow(flow_input))

    raise RuntimeError(
        "run_flow é síncrono e não pode ser chamado de dentro de um event loop. "
        "Use `await arun_flow(...)`."
    )
