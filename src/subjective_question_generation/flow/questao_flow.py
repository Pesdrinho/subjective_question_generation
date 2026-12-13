"""
Fluxo LangGraph Limpo para Geração de Questões Jurídicas

Implementação simplificada e manutenível usando LangGraph puro.
Cada etapa é modular e independente para facilitar manutenção.
"""

import asyncio
import json
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from langgraph.graph import END, StateGraph
from loguru import logger

# Importar rastreador de estado
from ..flow_logging.state_tracker import track_state
from ..models.schemas import (
    FlowInput,
    FlowResult,
    FlowState,
    QuestaoJuridica,
    TipoPeca,
    TipoQuestao,
)

# Importar utilitários para gestão de estado
from ..utils.state_helpers import (
    create_state_update,
    get_step_requirements,
    log_state_transition,
    validate_required_fields,
)
from ..utils.uso_tokens import iniciar_medicao, medidor_atual

# Importar as funções das etapas
from .etapas import (
    avaliar_gates,
    carregar_inputs,
    formatar_questao,
    gerar_explicacao_espelho,
    gerar_perguntas,
    gerar_quesitos,
    gerar_resposta,
    gerar_texto_apoio,
    preparar_contexto_geracao,
    realizar_pesquisa,
    selecionar_prompts,
    verificar_legislacao_citada,
)
from .etapas.gerar_explicacao_espelho import precisa_de_explicacao
from .resiliencia import POLITICA_GERACAO

load_dotenv()

# ===============================================
# DEFINIÇÃO DOS NÓS DO GRAFO
# ===============================================
# Cada nó recebe o estado e deve retornar um dicionário com as chaves do estado que modificou.

def run_carregar_inputs(state: FlowState):
    step_name = "carregar_inputs"
    
    # Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    # LOG: Estado antes da etapa
    logger.info(f"📥 [{step_name}] ESTADO ANTES:")
    logger.info(f"  📚 Disciplina: {state.disciplina}")
    logger.info(f"  📋 Tipo Questão: {state.tipo_questao}")
    logger.info(f"  ⚖️ Tipo Peça: {state.tipo_peca}")
    
    # Validar campos de entrada
    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)
    
    # Executar a etapa
    carregar_inputs(state=state, log_results=False)  # Usar nosso próprio logging
    
    # Preparar updates com campos modificados
    updates = {
        "execution_id": state.execution_id,
        "tempo_inicio": state.tempo_inicio,
        "current_step": step_name
    }
    
    # LOG: Estado depois da etapa
    logger.info(f"📤 [{step_name}] ESTADO DEPOIS:")
    logger.info(f"  🆔 Execution ID: {state.execution_id}")
    logger.info(f"  ⏱️ Tempo Início: {state.tempo_inicio}")
    
    # Log da transição
    log_state_transition(step_name, state, requirements["saida"])
    
    # Rastrear estado após execução
    track_state(step_name, state, "Inicialização dos dados de entrada e metadados do fluxo")
    
    # Retornar estado atualizado preservando todos os campos
    return create_state_update(state, updates, step_name)

def run_selecionar_prompts(state: FlowState):
    step_name = "selecionar_prompts"
    
    # Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    # LOG: Estado antes da etapa
    logger.info(f"📥 [{step_name}] ESTADO ANTES:")
    logger.info(f"  📋 Tipo Questão: {state.tipo_questao}")
    logger.info(f"  ⚖️ Tipo Peça: {state.tipo_peca}")
    
    # Validar campos de entrada
    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)
    
    # Executar a etapa
    selecionar_prompts(state=state, log_results=False) 
    
    # Preparar updates com campos modificados
    updates = {
        "prompts": state.prompts,
        "quesitos_fixos_config": state.quesitos_fixos_config
    }
    
    # LOG: Estado depois da etapa
    logger.info(f"📤 [{step_name}] ESTADO DEPOIS:")
    logger.info(f"  📋 Prompts carregados: {list(state.prompts.keys()) if state.prompts else []}")
    logger.info(f"  📊 Quesitos fixos config: {len(state.quesitos_fixos_config) if state.quesitos_fixos_config else 0} itens")
    
    # Log da transição
    log_state_transition(step_name, state, requirements["saida"])
    
    # Rastrear estado após execução
    track_state(step_name, state, "Carregamento de prompts e configurações de quesitos fixos")
    
    # Retornar estado atualizado preservando todos os campos
    return create_state_update(state, updates, step_name)

def run_realizar_pesquisa(state: FlowState):
    step_name = "realizar_pesquisa"
    
    # Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    # Validar campos de entrada
    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)
    
    # Executar a etapa
    realizar_pesquisa(state=state, log_results=False)  # Usar nosso próprio logging
    
    # Preparar updates com campos modificados
    # Todo campo alterado precisa aparecer aqui: o LangGraph descarta em
    # silêncio chave devolvida que não seja campo declarado do FlowState.
    updates = {
        "contexto_pesquisa": state.contexto_pesquisa,
        "fontes_pesquisa": state.fontes_pesquisa,
        "referencias_rag": state.referencias_rag,
        "fontes_com_falha": state.fontes_com_falha,
    }
    
    # Log da transição
    log_state_transition(step_name, state, requirements["saida"])
    
    # Rastrear estado após execução
    track_state(step_name, state, "Realização de pesquisa contextual para embasamento da questão")
    
    # Retornar estado atualizado preservando todos os campos
    return create_state_update(state, updates, step_name)

def run_gerar_texto_apoio(state: FlowState):
    step_name = "gerar_texto_apoio"
    
    # Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    # LOG: Estado antes da etapa
    logger.info(f"📥 [{step_name}] ESTADO ANTES:")
    logger.info(f"  📚 Disciplina: {state.disciplina}")
    logger.info(f"  📋 Prompts disponíveis: {list(state.prompts.keys()) if state.prompts else []}")
    
    # Validar campos de entrada
    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)
    
    # Executar a etapa
    gerar_texto_apoio(state=state, log_results=False)  # Usar nosso próprio logging
    
    # Preparar updates com campos modificados
    updates = {
        "texto_apoio": state.texto_apoio,
        "tipo_texto_apoio": state.tipo_texto_apoio
    }
    
    # LOG: Estado depois da etapa
    logger.info(f"📤 [{step_name}] ESTADO DEPOIS:")
    logger.info(f"  📝 Texto apoio: {len(state.texto_apoio) if state.texto_apoio else 0} chars")
    logger.info(f"  📊 Tipo: {state.tipo_texto_apoio}")
    
    # Log da transição
    log_state_transition(step_name, state, requirements["saida"])
    
    # Rastrear estado após execução
    track_state(step_name, state, "Geração do texto de apoio (caso jurídico/situação fática)")
    
    # Retornar estado atualizado preservando todos os campos
    return create_state_update(state, updates, step_name)

def run_gerar_perguntas(state: FlowState):
    step_name = "gerar_perguntas"
    
    # Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    # LOG: Estado antes da etapa
    logger.info(f"📥 [{step_name}] ESTADO ANTES:")
    logger.info(f"  📚 Disciplina: {state.disciplina}")
    logger.info(f"  📝 Texto apoio recebido: {len(state.texto_apoio) if state.texto_apoio else 0} chars")
    logger.info(f"  📋 Prompts disponíveis: {list(state.prompts.keys()) if state.prompts else []}")
    
    # Validar campos de entrada
    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)
    
    # Executar a etapa
    gerar_perguntas(state=state, log_results=False)  # Usar nosso próprio logging
    
    # Preparar updates com campos modificados
    updates = {
        "perguntas": state.perguntas
    }
    
    # LOG: Estado depois da etapa
    logger.info(f"📤 [{step_name}] ESTADO DEPOIS:")
    logger.info(f"  ❓ Perguntas: {len(state.perguntas) if state.perguntas else 0} itens")
    logger.info(f"  🔍 Transmissão: texto_apoio ({len(state.texto_apoio)} chars) -> perguntas ({len(state.perguntas)} itens) ✓")
    
    # Log da transição
    log_state_transition(step_name, state, requirements["saida"])
    
    # Rastrear estado após execução
    track_state(step_name, state, "Geração das perguntas estruturadas baseadas no texto de apoio")
    
    # Retornar estado atualizado preservando todos os campos
    return create_state_update(state, updates, step_name)

def run_gerar_resposta(state: FlowState):
    step_name = "gerar_resposta"
    
    # Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    # LOG: Estado antes da etapa
    logger.info(f"📥 [{step_name}] ESTADO ANTES:")
    logger.info(f"  📝 Texto apoio recebido: {len(state.texto_apoio) if state.texto_apoio else 0} chars")
    logger.info(f"  ❓ Perguntas recebidas: {len(state.perguntas) if state.perguntas else 0} itens")
    
    # Validar campos de entrada
    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)
    
    # Executar a etapa
    gerar_resposta(state=state, log_results=False)  # Usar nosso próprio logging
    
    # Preparar updates com campos modificados
    updates = {
        "padrao_resposta": state.padrao_resposta
    }
    
    # LOG: Estado depois da etapa
    logger.info(f"📤 [{step_name}] ESTADO DEPOIS:")
    logger.info(f"  📋 Padrão resposta: {len(state.padrao_resposta) if state.padrao_resposta else 0} chars")
    logger.info("  🔍 Transmissão: texto_apoio + perguntas -> padrao_resposta ✓")
    
    # Log da transição
    log_state_transition(step_name, state, requirements["saida"])
    
    # Rastrear estado após execução
    track_state(step_name, state, "Geração do padrão de resposta esperado para a questão")
    
    # Retornar estado atualizado preservando todos os campos
    return create_state_update(state, updates, step_name)

def run_gerar_quesitos(state: FlowState):
    step_name = "gerar_quesitos"
    
    # Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    # LOG: Estado antes da etapa
    logger.info(f"📥 [{step_name}] ESTADO ANTES:")
    logger.info(f"  📋 Padrão resposta recebido: {len(state.padrao_resposta) if state.padrao_resposta else 0} chars")
    
    # Validar campos de entrada
    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)
    
    # Executar a etapa
    gerar_quesitos(state=state, log_results=False)  # Usar nosso próprio logging
    
    # Preparar updates com campos modificados
    updates = {
        "quesitos_variaveis": state.quesitos_variaveis
    }
    
    # LOG: Estado depois da etapa
    logger.info(f"📤 [{step_name}] ESTADO DEPOIS:")
    logger.info(f"  📊 Quesitos variáveis: {len(state.quesitos_variaveis) if state.quesitos_variaveis else 0} itens")
    logger.info("  🔍 Transmissão: padrao_resposta -> quesitos_variaveis ✓")
    
    # Log da transição
    log_state_transition(step_name, state, requirements["saida"])
    
    # Rastrear estado após execução
    track_state(step_name, state, "Geração dos quesitos variáveis específicos para avaliação")
    
    # Retornar estado atualizado preservando todos os campos
    return create_state_update(state, updates, step_name)

def run_formatar_questao(state: FlowState):
    step_name = "formatar_questao"
    
    # Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    # LOG: Estado antes da etapa
    logger.info(f"📥 [{step_name}] ESTADO ANTES:")
    logger.info(f"  📝 Texto apoio: {len(state.texto_apoio) if state.texto_apoio else 0} chars")
    logger.info(f"  ❓ Perguntas: {len(state.perguntas) if state.perguntas else 0} itens")
    logger.info(f"  📋 Padrão resposta: {len(state.padrao_resposta) if state.padrao_resposta else 0} chars")
    logger.info(f"  📊 Quesitos variáveis: {len(state.quesitos_variaveis) if state.quesitos_variaveis else 0} itens")
    logger.info(f"  📋 Quesitos fixos config: {len(state.quesitos_fixos_config) if state.quesitos_fixos_config else 0} itens")
    
    # Validar campos de entrada
    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)
    
    # Executar a etapa
    formatar_questao(state=state, log_results=False)  # Usar nosso próprio logging
    
    # Preparar updates com campos modificados
    updates = {
        "questao_final": state.questao_final
    }
    
    # LOG: Estado depois da etapa
    logger.info(f"📤 [{step_name}] ESTADO DEPOIS:")
    if state.questao_final:
        logger.info("  ✅ Questão final formatada com sucesso")
        logger.info(f"  🆔 ID: {state.questao_final.id_questao}")
        logger.info(f"  📊 Quesitos fixos: {len(state.questao_final.quesitos_fixos)} itens")
        logger.info(f"  📊 Quesitos específicos: {len(state.questao_final.quesitos_especificos)} itens")
        logger.info("  🔍 Transmissão: todos os dados -> questao_final ✓")
    else:
        logger.error("  ❌ Questão final não foi gerada")
    
    # Log da transição
    log_state_transition(step_name, state, requirements["saida"])
    
    # Rastrear estado após execução
    track_state(step_name, state, "Formatação final da questão jurídica completa")
    
    # Retornar estado atualizado preservando todos os campos
    return create_state_update(state, updates, step_name)

def run_avaliar_gates(state: FlowState):
    step_name = "avaliar_gates"

    if isinstance(state, dict):
        state = FlowState(**state)

    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)

    avaliar_gates(state=state, log_results=True)

    updates = {
        "auditoria_validacao": state.auditoria_validacao,
    }

    log_state_transition(step_name, state, requirements["saida"])
    track_state(step_name, state, "Avaliação dos gates de qualidade em modo observação")

    return create_state_update(state, updates, step_name)


async def run_preparar_contexto_geracao(state: FlowState):
    step_name = "preparar_contexto_geracao"

    if isinstance(state, dict):
        state = FlowState(**state)

    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)

    await preparar_contexto_geracao(state=state)

    updates = {
        "material_pesquisado": state.material_pesquisado,
        "generation_context_id": state.generation_context_id,
        "generation_context_hash": state.generation_context_hash,
        "context_ready": state.context_ready,
        "resumo_evidencia": state.resumo_evidencia,
        "consulta_jurisprudencia": state.consulta_jurisprudencia,
        "fontes_com_falha": state.fontes_com_falha,
    }

    log_state_transition(step_name, state, requirements["saida"])
    track_state(step_name, state, "Pesquisa em fontes oficiais e congelamento do contexto")

    return create_state_update(state, updates, step_name)


async def run_verificar_legislacao_citada(state: FlowState):
    step_name = "verificar_legislacao_citada"

    if isinstance(state, dict):
        state = FlowState(**state)

    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)

    await verificar_legislacao_citada(state=state)

    updates = {
        "legislacao_consultada": state.legislacao_consultada,
        "contexto_legislacao": state.contexto_legislacao,
        "fontes_com_falha": state.fontes_com_falha,
    }

    log_state_transition(step_name, state, requirements["saida"])
    track_state(step_name, state, "Apuração determinística das normas citadas no texto gerado")

    return create_state_update(state, updates, step_name)


async def run_gerar_explicacao_espelho(state: FlowState):
    step_name = "gerar_explicacao_espelho"

    if isinstance(state, dict):
        state = FlowState(**state)

    requirements = get_step_requirements()[step_name]
    validate_required_fields(state, requirements["entrada"], step_name)

    await gerar_explicacao_espelho(state=state)

    updates = {
        "explicacao_espelho": state.explicacao_espelho,
    }

    log_state_transition(step_name, state, requirements["saida"])
    track_state(step_name, state, "Explicação ponto a ponto do espelho (peça e parecer)")

    return create_state_update(state, updates, step_name)


def rota_apos_gates(state: FlowState) -> str:
    """Peça e parecer passam pela explicação do espelho; as demais vão direto à formatação."""
    return "gerar_explicacao_espelho" if precisa_de_explicacao(state) else "formatar_questao"


# ===============================================
# CONSTRUÇÃO E EXECUÇÃO DO GRAFO
# ===============================================

def get_questao_graph():
    """Constrói e compila o grafo de geração de questões."""
    workflow = StateGraph(FlowState)

    # Nós determinísticos: falham por dado faltando, e repetir não traz o dado
    # de volta.
    workflow.add_node("carregar_inputs", run_carregar_inputs)
    workflow.add_node("selecionar_prompts", run_selecionar_prompts)
    workflow.add_node("realizar_pesquisa", run_realizar_pesquisa)
    workflow.add_node("formatar_questao", run_formatar_questao)
    # Varredura determinística do texto gerado. Sem LLM e, nesta fase, sem
    # rede: por isso não precisa de política de repetição.
    workflow.add_node("verificar_legislacao_citada", run_verificar_legislacao_citada)
    # Gates em modo observação. Determinístico e sem rede: lê o bundle já
    # persistido em disco, não volta às fontes. Ver flow/etapas/avaliar_gates.py.
    workflow.add_node("avaliar_gates", run_avaliar_gates)
    # Pesquisa em fonte oficial e congelamento. Roda ANTES da geração porque a
    # questão deve derivar do material recuperado; depois, ele serviria no
    # máximo para conferir o que o modelo já tinha inventado.
    workflow.add_node("preparar_contexto_geracao", run_preparar_contexto_geracao)

    # Nós que chamam LLM: repetição vale a pena porque a falha é quase sempre
    # do provedor, e perder um deles descarta a geração inteira já paga.
    # Ver flow/resiliencia.py.
    workflow.add_node("gerar_texto_apoio", run_gerar_texto_apoio, retry_policy=POLITICA_GERACAO)
    workflow.add_node("gerar_perguntas", run_gerar_perguntas, retry_policy=POLITICA_GERACAO)
    workflow.add_node("gerar_resposta", run_gerar_resposta, retry_policy=POLITICA_GERACAO)
    workflow.add_node("gerar_quesitos", run_gerar_quesitos, retry_policy=POLITICA_GERACAO)
    # Só peça e parecer chegam aqui (aresta condicional abaixo). Laço curto de
    # ferramentas com teto fixo; ver flow/etapas/gerar_explicacao_espelho.py.
    workflow.add_node(
        "gerar_explicacao_espelho",
        run_gerar_explicacao_espelho,
        retry_policy=POLITICA_GERACAO,
    )

    # Definir as arestas (a sequência de execução)
    workflow.set_entry_point("carregar_inputs")
    workflow.add_edge("carregar_inputs", "selecionar_prompts")
    workflow.add_edge("selecionar_prompts", "realizar_pesquisa")
    workflow.add_edge("realizar_pesquisa", "preparar_contexto_geracao")
    workflow.add_edge("preparar_contexto_geracao", "gerar_texto_apoio")
    workflow.add_edge("gerar_texto_apoio", "gerar_perguntas")
    workflow.add_edge("gerar_perguntas", "gerar_resposta")
    # Entre a resposta e os quesitos: é preciso que o texto já exista para
    # varrê-lo, e o resultado precisa estar disponível antes da formatação.
    workflow.add_edge("gerar_resposta", "verificar_legislacao_citada")
    workflow.add_edge("verificar_legislacao_citada", "gerar_quesitos")
    # Depois dos quesitos porque o validador de escopo os varre também; antes da
    # formatação porque é lá que o bloco de auditoria é projetado na saída.
    workflow.add_edge("gerar_quesitos", "avaliar_gates")
    # Depois dos gates, que seguem observando só o enunciado e o espelho; antes
    # da formatação, que projeta a explicação na saída. A explicação precisa da
    # legislação já verificada, por isso vem depois de `verificar_legislacao_citada`.
    workflow.add_conditional_edges(
        "avaliar_gates",
        rota_apos_gates,
        {
            "gerar_explicacao_espelho": "gerar_explicacao_espelho",
            "formatar_questao": "formatar_questao",
        },
    )
    workflow.add_edge("gerar_explicacao_espelho", "formatar_questao")
    
    # A formatação é o último passo
    workflow.add_edge("formatar_questao", END)

    # Compilar o grafo
    return workflow.compile()

def _salvar_output_json(questao_final: QuestaoJuridica, tempo_execucao: float) -> str:
    """
    Salva o output do fluxo em arquivo JSON para debug.
    
    Args:
        questao_final: Questão jurídica gerada
        tempo_execucao: Tempo total de execução
        
    Returns:
        str: Caminho do arquivo salvo
    
    Raises:
        Exception: Se houver erro ao salvar
    """
    
    try:
        # ✅ CRIAR DIRETÓRIO DE OUTPUTS SE NÃO EXISTIR
        outputs_dir = Path("outputs")
        outputs_dir.mkdir(exist_ok=True)
        
        # Gerar timestamp e nome do arquivo
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        nome_arquivo = f"questao_output_{timestamp}.json"
        caminho_arquivo = outputs_dir / nome_arquivo
        
        # Dados para salvar
        output_data = {
            "timestamp": timestamp,
            "tempo_execucao": tempo_execucao,
            "questao_juridica": questao_final.model_dump() if hasattr(questao_final, 'model_dump') else questao_final.__dict__,
            "metadata": {
                "sistema_versao": "2.0.0",
                "fluxo": "questao_flow_langgraph",
                "formatador": "deterministico_simplificado"
            }
        }
        
        # Salvar arquivo
        with open(caminho_arquivo, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
        
        logger.info(f"💾 Output salvo em: {caminho_arquivo}")
        return caminho_arquivo
        
    except Exception as e:
        logger.error(f"❌ Erro ao salvar output JSON: {e}")
        return ""

# ===============================================
# FUNÇÃO DE ENTRADA DO FLUXO
# ===============================================

async def arun_flow(
    disciplina: str = "Direito Civil",
    tipo_questao: str = "padrao",
    tipo_peca: str | None = None,
) -> FlowResult:
    """
    Execução do fluxo de geração de questões jurídicas.

    **Assíncrona é a forma primitiva**; `run_flow` é a fachada síncrona.

    A inversão existe porque os clientes das fontes jurídicas oficiais são
    `httpx.AsyncClient`, e um único nó `async` no grafo torna `app.invoke()`
    inválido — o grafo inteiro passa a exigir `ainvoke`. Isso elimina também o
    `ThreadPoolExecutor` que o `flow_executor` usava para não bloquear o loop.

    Nós síncronos continuam funcionando sob `ainvoke`: o LangGraph os envolve
    em `RunnableCallable` e os despacha ao executor padrão, sem bloquear o
    event loop.
    
    Args:
        disciplina: Disciplina jurídica (ex: "Direito Civil")
        tipo_questao: Tipo da questão ("padrao", "parecer", "peca") 
        tipo_peca: Tipo de peça processual (apenas para tipo_questao="peca")

    Returns:
        FlowResult: Resultado estruturado da execução (sucesso ou erro)
    """
    
    tempo_inicio = time.time()
    
    # Log inicial com input detalhado
    logger.info("🚀 EXECUTANDO FLUXO DE GERAÇÃO DE QUESTÕES")
    logger.info("📋 PARÂMETROS DE ENTRADA:")
    logger.info(f"  📚 Disciplina: {disciplina}")
    logger.info(f"  📋 Tipo Questão: {tipo_questao}")
    if tipo_peca:
        logger.info(f"  ⚖️ Tipo Peça: {tipo_peca}")
    
    try:
        
        tipo_questao_enum = TipoQuestao(tipo_questao)
        tipo_peca_enum = TipoPeca(tipo_peca) if tipo_peca else None
        
        # Criar FlowInput
        flow_input = FlowInput(
            disciplina=disciplina,
            tipo_questao=tipo_questao_enum,
            tipo_peca=tipo_peca_enum,
        )
        
        logger.info("✅ FlowInput criado e validado com sucesso")
        
        # Inicializar rastreamento de estado
        from ..flow_logging.state_tracker import initialize_state_tracking
        execution_id = f"flow_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        initialize_state_tracking(execution_id)
        logger.info(f"🎯 Rastreamento de estado inicializado - ID: {execution_id}")

        # Zerar a contagem de tokens desta execução. Precisa vir antes do
        # grafo: quem contabiliza são os nós.
        medidor = iniciar_medicao()
        
        # Obter e executar grafo
        app = get_questao_graph()
        
        # Estado inicial com dados do FlowInput
        initial_state = {
            "disciplina": flow_input.disciplina,
            "tipo_questao": flow_input.tipo_questao,
            "tipo_peca": flow_input.tipo_peca,
            
            # Campos que serão preenchidos durante o fluxo
            "prompts": {},  # Corrijo: era prompts_selecionados
            "quesitos_fixos_config": {},
            "contexto_pesquisa": "",
            "fontes_pesquisa": [],
            "texto_apoio": "",
            "tipo_texto_apoio": "",
            "perguntas": [],
            "padrao_resposta": "",
            "quesitos_variaveis": [],
            "questao_final": None,
            "referencias_rag": [],
            "current_step": "initialized",
            "execution_id": "",
            "tempo_inicio": tempo_inicio
        }

        logger.info("⚡ Iniciando execução do grafo LangGraph...")
        final_state = await app.ainvoke(initial_state)

        # Extrair questão final do estado
        questao_final = final_state.get("questao_final")
        logger.info(f"🔍 DEBUG - questao_final encontrada: {questao_final is not None}")
        if not questao_final:
            tempo_execucao = time.time() - tempo_inicio
            return FlowResult(
                status="error",
                tempo_execucao=tempo_execucao,
                error_message="Questão final não foi gerada pelo fluxo",
                error_type="ValueError",
                uso_tokens=medidor.resumo(),
            )

        # Calcular tempo final
        tempo_execucao = time.time() - tempo_inicio

        # ✅ NOVO: Salvar output em JSON para debug
        logger.info("💾 Salvando output em JSON para debug...")
        arquivo_salvo = _salvar_output_json(questao_final, tempo_execucao)

        # Indexa a questão pelo id para a rota de correção (`POST /corrigir-questao`)
        # achar o espelho. O arquivo de debug acima tem nome por timestamp, não
        # por id. Falha aqui não pode custar uma geração já paga: a correção
        # ainda acha a questão pela varredura do diretório legado.
        try:
            from ..grading.repositorio import salvar_questao

            salvar_questao(questao_final)
        except Exception as e:
            logger.warning(f"⚠️ Questão não indexada para correção: {e}")

        # Obter resumo do rastreamento de estado
        from ..flow_logging.state_tracker import get_tracking_summary
        tracking_summary = get_tracking_summary()
        if tracking_summary.get("status") != "No tracking initialized":
            logger.info("📊 Arquivos de estado do fluxo salvos:")
            logger.info(f"  📄 JSON: {tracking_summary['files']['json']}")
            logger.info(f"  📖 Legível: {tracking_summary['files']['readable']}")

        # Log final com output detalhado
        logger.info("✅ FLUXO EXECUTADO COM SUCESSO!")
        logger.info("📊 RESULTADO FINAL:")
        logger.info(f"  🆔 ID Questão: {questao_final.id_questao}")
        logger.info(f"  📚 Disciplina: {questao_final.disciplina}")
        logger.info(f"  📝 Texto Apoio: {len(questao_final.texto_apoio)} chars")
        logger.info(f"  ❓ Perguntas: {len(questao_final.perguntas)}")
        logger.info(f"  📋 Padrão Resposta: {len(questao_final.padrao_resposta)} chars")
        logger.info(f"  📊 Quesitos: {len(questao_final.quesitos_especificos)}")
        logger.info(f"  ⏱️ Tempo Total: {tempo_execucao:.2f}s")
        logger.info(
            f"  🪙 Tokens: {medidor.tokens_entrada} entrada + {medidor.tokens_saida} saída "
            f"= {medidor.tokens_total} em {len(medidor.chamadas)} chamada(s)"
        )
        if arquivo_salvo:
            logger.info(f"  💾 Output salvo: {arquivo_salvo}")

        return FlowResult(
            status="success",
            questao_gerada=questao_final,
            tempo_execucao=tempo_execucao,
            arquivo_salvo=str(arquivo_salvo),  # ✅ FIXO: Converter Path para string
            uso_tokens=medidor.resumo(),
        )
        
    except Exception as e:
        tempo_execucao = time.time() - tempo_inicio
        
        logger.error(f"❌ ERRO NA EXECUÇÃO DO FLUXO: {e}")
        logger.error(f"❌ Tipo do erro: {type(e).__name__}")
        import traceback
        logger.error(f"❌ Traceback: {traceback.format_exc()}")
        
        # `medidor_atual()` em vez da variável local: este except também pega
        # falhas anteriores a `iniciar_medicao()`, como validação do FlowInput.
        medidor_parcial = medidor_atual()

        return FlowResult(
            status="error",
            tempo_execucao=tempo_execucao,
            error_message=str(e),
            error_type=type(e).__name__,
            uso_tokens=medidor_parcial.resumo() if medidor_parcial else None,
        )


def run_flow(
    disciplina: str = "Direito Civil",
    tipo_questao: str = "padrao",
    tipo_peca: str | None = None,
) -> FlowResult:
    """
    Fachada síncrona de `arun_flow`, para pontos de entrada sem event loop
    (`run.py`, `scripts/`, testes síncronos).

    **Inválida dentro de um event loop.** Quem já está num contexto assíncrono
    — a API, por exemplo — deve aguardar `arun_flow` diretamente. A guarda
    abaixo existe porque `asyncio.run()` dentro de um loop em execução levanta
    um RuntimeError cuja mensagem não indica o que fazer.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(arun_flow(disciplina, tipo_questao, tipo_peca))

    raise RuntimeError(
        "run_flow é síncrono e não pode ser chamado de dentro de um event loop. "
        "Use `await arun_flow(...)`."
    )
