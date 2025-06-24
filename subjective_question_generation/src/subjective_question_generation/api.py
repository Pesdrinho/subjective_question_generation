#!/usr/bin/env python
"""
API otimizada para o gerador de questões jurídicas.

Este módulo fornece uma API simplificada e otimizada para produção,
com logging detalhado e payload mínimo.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import asyncio
import time
import logging
from datetime import datetime

from .models import FlowInput, FlowOutput
from .main import executar_fluxo_principal
from .constants import MATERIAS, MATERIAS_OPCOES
from .models.base import TipoQuestao, TipoPeca

# Configurar logging específico para API
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
api_logger = logging.getLogger("api")

app = FastAPI(
    title="API de Geração de Questões Subjetivas para Concursos Públicos",
    description="API otimizada para geração de questões subjetivas para concursos públicos",
    version="1.1.0"
)

# Armazenamento de tarefas em background
tarefas_em_andamento = {}


class PayloadEntrada(BaseModel):
    """Modelo de entrada para a API - apenas disciplina necessária."""
    disciplina: str = Field(
        description="Disciplina jurídica para geração da questão",
        example="Direito Constitucional"
    )
    tipo_questao: TipoQuestao = Field(
        description="Tipo de questão a ser gerada",
        default=TipoQuestao.PADRAO,
        example="padrao"
    )
    tipo_peca: Optional[TipoPeca] = Field(
        description="Tipo específico de peça processual (obrigatório se tipo_questao for 'peca')",
        default=None,
        example="contestacao"
    )


class APIResponse(BaseModel):
    """Modelo de resposta da API."""
    status: str
    mensagem: str
    dados: Optional[Dict[str, Any]] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class StatusTarefa(BaseModel):
    """Modelo para o status de uma tarefa em andamento."""
    id_tarefa: str
    status: str
    progresso: int = 0
    resultado: Optional[Dict[str, Any]] = None
    logs: Optional[list] = []


@app.get("/")
async def root():
    """Rota raiz da API."""
    api_logger.info("Acessando rota raiz da API")
    return {
        "mensagem": "API de Geração de Questões Subjetivas para Concursos Públicos v1.0.1",
        "status": "online",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/materias", response_model=APIResponse)
async def listar_materias():
    """Lista todas as matérias disponíveis para geração de questões."""
    api_logger.info("Listando matérias disponíveis")
    return APIResponse(
        status="success",
        mensagem="Matérias disponíveis",
        dados={"materias": MATERIAS_OPCOES, "total": len(MATERIAS_OPCOES)}
    )


async def gerar_questao_background(tarefa_id: str, payload: PayloadEntrada):
    """Executa a geração de questão em background com logs detalhados."""
    task_logger = logging.getLogger(f"task-{tarefa_id[:8]}")
    
    try:
        task_logger.info(f"🚀 INICIANDO TAREFA: {tarefa_id}")
        task_logger.info(f"📚 Disciplina solicitada: {payload.disciplina}")
        
        # Atualizar status inicial
        tarefas_em_andamento[tarefa_id].update({
            "status": "iniciando",
            "progresso": 5,
            "logs": [f"{datetime.now().isoformat()}: Tarefa iniciada"]
        })
        
        # Converter payload para FlowInput
        task_logger.info("🔄 Convertendo payload para FlowInput...")
        flow_input = FlowInput(
            disciplina=payload.disciplina,
            tipo_questao=payload.tipo_questao,
            tipo_peca=payload.tipo_peca
        )
        
        tarefas_em_andamento[tarefa_id].update({
            "status": "processando",
            "progresso": 10,
            "logs": tarefas_em_andamento[tarefa_id]["logs"] + [
                f"{datetime.now().isoformat()}: FlowInput criado com sucesso"
            ]
        })
        
        # Executar o fluxo de geração
        task_logger.info("⚡ Executando fluxo de geração...")
        start_time = datetime.now()
        
        tarefas_em_andamento[tarefa_id].update({
            "progresso": 30,
            "logs": tarefas_em_andamento[tarefa_id]["logs"] + [
                f"{datetime.now().isoformat()}: Iniciando execução do fluxo"
            ]
        })
        
        resultado = await executar_fluxo_principal(flow_input)
        
        execution_time = (datetime.now() - start_time).total_seconds()
        
        task_logger.info(f"✅ FLUXO CONCLUÍDO em {execution_time:.2f}s")
        task_logger.info(f"📊 Status do resultado: {resultado.status}")

        # Atualizar status com o resultado
        if resultado.status == "success":
            task_logger.info("🎉 QUESTÃO GERADA COM SUCESSO!")
            
            tarefas_em_andamento[tarefa_id].update({
                "status": "concluido",
                "progresso": 100,
                "resultado": {
                    "questao": resultado.questao.model_dump() if resultado.questao else None,
                    "arquivo_salvo": resultado.arquivo_salvo,
                    "status": resultado.status,
                    "mensagem": resultado.mensagem,
                    "tempo_execucao": execution_time,
                    "metadata": {
                        "flow_id": resultado.flow_metadata.flow_id if resultado.flow_metadata else None,
                        "tokens_utilizados": resultado.flow_metadata.total_tokens_used if resultado.flow_metadata else 0,
                        "ambiente": flow_input.environment
                    }
                },
                "logs": tarefas_em_andamento[tarefa_id]["logs"] + [
                    f"{datetime.now().isoformat()}: Questão gerada com sucesso!",
                    f"{datetime.now().isoformat()}: Tempo total: {execution_time:.2f}s"
                ]
            })
        else:
            task_logger.warning(f"⚠️ Execução finalizada com status: {resultado.status}")
            tarefas_em_andamento[tarefa_id].update({
                "status": "erro",
                "progresso": 100,
                "mensagem": resultado.mensagem,
                "logs": tarefas_em_andamento[tarefa_id]["logs"] + [
                    f"{datetime.now().isoformat()}: Erro - {resultado.mensagem}"
                ]
            })
    
    except Exception as e:
        error_msg = f"Erro interno: {str(e)}"
        task_logger.error(f"❌ {error_msg}")
        
        # Em caso de erro, atualizar o status
        tarefas_em_andamento[tarefa_id].update({
            "status": "erro",
            "progresso": 100,
            "mensagem": error_msg,
            "logs": tarefas_em_andamento[tarefa_id]["logs"] + [
                f"{datetime.now().isoformat()}: ERRO - {error_msg}"
            ]
        })


@app.post("/gerar-questao", response_model=APIResponse)
async def iniciar_geracao_questao(background_tasks: BackgroundTasks, payload: PayloadEntrada):
    """Inicia o processo otimizado de geração de uma questão jurídica."""
    api_logger.info(f"📥 NOVA REQUISIÇÃO: {payload.disciplina}")
    
    try:
        # Validar se a disciplina existe
        if payload.disciplina not in MATERIAS_OPCOES:
            api_logger.warning(f"❌ Disciplina inválida: {payload.disciplina}")
            raise HTTPException(
                status_code=400,
                detail=f"Disciplina '{payload.disciplina}' não encontrada. Opções: {', '.join(MATERIAS_OPCOES)}"
            )
        
        # Validar tipo de peça se necessário
        if payload.tipo_questao == TipoQuestao.PECA and not payload.tipo_peca:
            api_logger.warning(f"❌ Tipo de peça obrigatório para questão tipo PEÇA")
            raise HTTPException(
                status_code=400,
                detail="Tipo de peça é obrigatório quando tipo_questao é 'peca'"
            )
        
        # Gerar ID único para a tarefa
        from uuid import uuid4
        tarefa_id = str(uuid4())
        
        api_logger.info(f"🆔 ID da tarefa gerado: {tarefa_id}")
        
        # Inicializar entrada na lista de tarefas
        tarefas_em_andamento[tarefa_id] = {
            "status": "criado",
            "progresso": 0,
            "disciplina": payload.disciplina,
            "tipo_questao": payload.tipo_questao.value,
            "tipo_peca": payload.tipo_peca.value if payload.tipo_peca else None,
            "timestamp_inicio": datetime.now().isoformat(),
            "logs": [f"{datetime.now().isoformat()}: Tarefa criada"]
        }
        
        # Iniciar a tarefa em background
        background_tasks.add_task(gerar_questao_background, tarefa_id, payload)
        
        api_logger.info(f"🚀 Tarefa {tarefa_id[:8]}... iniciada em background")
        
        # Retornar o ID da tarefa para acompanhamento
        return APIResponse(
            status="iniciado",
            mensagem=f"Geração de questão iniciada para '{payload.disciplina}'",
            dados={
                "id_tarefa": tarefa_id,
                "disciplina": payload.disciplina,
                "configuracao": {
                    "numero_perguntas": 2,
                    "nivel_complexidade": "intermediário",
                    "ambiente": "prod"
                }
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        api_logger.error(f"❌ Erro inesperado: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno: {str(e)}"
        )


@app.get("/status-tarefa/{tarefa_id}", response_model=APIResponse)
async def verificar_status_tarefa_detalhado(tarefa_id: str):
    """Verifica o status detalhado de uma tarefa de geração de questão."""
    if tarefa_id not in tarefas_em_andamento:
        api_logger.warning(f"🔍 Tarefa não encontrada: {tarefa_id}")
        raise HTTPException(
            status_code=404,
            detail=f"Tarefa {tarefa_id} não encontrada"
        )
    
    tarefa = tarefas_em_andamento[tarefa_id]
    api_logger.info(f"📊 Consultando status da tarefa {tarefa_id[:8]}... Status: {tarefa['status']}")
    
    return APIResponse(
        status="success",
        mensagem=f"Status da tarefa {tarefa_id[:8]}...",
        dados={
            "id_tarefa": tarefa_id,
            "status": tarefa["status"],
            "progresso": tarefa["progresso"],
            "disciplina": tarefa["disciplina"],
            "tipo_questao": tarefa.get("tipo_questao", "padrao"),
            "tipo_peca": tarefa.get("tipo_peca"),
            "timestamp_inicio": tarefa["timestamp_inicio"],
            "resultado": tarefa.get("resultado"),
            "mensagem_erro": tarefa.get("mensagem"),
            "logs_recentes": tarefa.get("logs", [])[-5:]  # Últimos 5 logs
        }
    )


@app.get("/estatisticas", response_model=APIResponse)
async def obter_estatisticas_sistema():
    """Obtém estatísticas detalhadas do sistema."""
    api_logger.info("📈 Consultando estatísticas do sistema")
    
    try:
        # Criar FlowManager temporário para obter estatísticas
        from .flow import FlowManager
        flow_manager = FlowManager()
        stats = flow_manager.obter_estatisticas()
        
        return APIResponse(
            status="success",
            mensagem="Estatísticas do sistema",
            dados={
                "estatisticas_gerais": {
                    "total_execucoes": stats["total_executions"],
                    "execucoes_com_sucesso": stats["successful_executions"],
                    "execucoes_com_falha": stats["failed_executions"],
                    "taxa_sucesso": f"{stats['success_rate']:.1%}",
                    "tempo_medio_execucao": f"{stats['average_duration']:.2f}s"
                },
                "estatisticas_por_tipo": stats.get("statistics_by_type", {}),
                "tarefas_em_andamento": len(tarefas_em_andamento),
                "timestamp": datetime.now().isoformat()
            }
        )
    
    except Exception as e:
        api_logger.error(f"❌ Erro ao obter estatísticas: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno ao obter estatísticas: {str(e)}"
        )


@app.get("/tipos-questao", response_model=APIResponse)
async def listar_tipos_questao():
    """Lista todos os tipos de questão disponíveis com suas descrições."""
    api_logger.info("📋 Listando tipos de questão disponíveis")
    
    tipos_info = {
        "parecer": {
            "nome": "Parecer Jurídico",
            "descricao": "Narrativa de situação com dúvida jurídica (max 120 linhas) + 3 perguntas específicas",
            "estrutura": "Relatório + Fundamentação + Conclusão",
            "quesitos": "6 quesitos formais obrigatórios",
            "numero_perguntas": 3
        },
        "peca": {
            "nome": "Peça Processual",
            "descricao": "Situação fática processual + 1 comando de defesa/interpretação",
            "tipos_disponiveis": [tipo.value for tipo in TipoPeca],
            "estrutura": "Estratégia processual focada na defesa",
            "quesitos": "Quesitos específicos de defesa processual",
            "numero_perguntas": 1
        },
        "padrao": {
            "nome": "Questão Padrão",
            "descricao": "Texto corrido + perguntas diretas (estrutura tradicional)",
            "estrutura": "Texto de apoio + perguntas didáticas",
            "quesitos": "Quesitos focados em conhecimento técnico",
            "numero_perguntas": "2 (configurável)"
        }
    }
    
    return APIResponse(
        status="success",
        mensagem="Tipos de questão disponíveis",
        dados={
            "tipos": tipos_info,
            "total_tipos": len(tipos_info)
        }
    )


def iniciar_api():
    """Função para iniciar a API usando uvicorn."""
    import uvicorn
    api_logger.info("🌐 Iniciando servidor da API...")
    uvicorn.run("src.subjective_question_generation.api:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    # Exemplo de como usar a API programaticamente
    import asyncio
    from pprint import pprint
    
    print("Exemplo de uso da função executar_fluxo_principal diretamente:")
    
    # Criar o payload de entrada
    payload_exemplo = PayloadEntrada(disciplina="Direito Constitucional")
    
    # Converter para FlowInput
    flow_input = FlowInput(disciplina=payload_exemplo.disciplina)
    
    # Executar o fluxo
    print(f"Gerando questão para {payload_exemplo.disciplina}...")
    import asyncio
    resultado = asyncio.run(executar_fluxo_principal(flow_input))
    
    # Mostrar o resultado
    print(f"Status: {resultado.status}")
    print(f"Mensagem: {resultado.mensagem}")
    if hasattr(resultado, 'arquivo_salvo'):
        print(f"Arquivo salvo: {resultado.arquivo_salvo}")
    
    # Iniciar a API após o exemplo
    print("\nIniciando a API...")
    iniciar_api() 