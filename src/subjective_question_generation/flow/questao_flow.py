"""
Fluxo LangGraph Limpo para Geração de Questões Jurídicas

Implementação simplificada e manutenível usando LangGraph puro.
Cada etapa é modular e independente para facilitar manutenção.
"""

import os
import json
from datetime import datetime
from dotenv import load_dotenv
from loguru import logger
import time
from pathlib import Path

from langgraph.graph import StateGraph, END

from ..models.schemas import (
    FlowState, FlowInput, QuestaoJuridica, TipoQuestao, TipoPeca,
    FlowResult
)

# Importar as funções das etapas
from .etapas import (
    carregar_inputs,
    selecionar_prompts,
    realizar_pesquisa,
    gerar_questoes,
    gerar_resposta,
    gerar_quesitos,
    formatar_questao
)

load_dotenv()

# ===============================================
# DEFINIÇÃO DOS NÓS DO GRAFO
# ===============================================
# Cada nó recebe o estado e deve retornar um dicionário com as chaves do estado que modificou.

def run_carregar_inputs(state: FlowState):
    logger.info("🔄 Nó: carregar_inputs")
    # ✅ CORREÇÃO: Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    carregar_inputs(state=state, log_results=True)
    return {
        "disciplina": state.disciplina,
        "tipo_questao": state.tipo_questao,
        "tipo_peca": state.tipo_peca,
        "execution_id": state.execution_id,
        "tempo_inicio": state.tempo_inicio,
        "prompts": getattr(state, 'prompts', {}),
        "quesitos_fixos_config": getattr(state, 'quesitos_fixos_config', {}),
        "contexto_pesquisa": getattr(state, 'contexto_pesquisa', ''),
        "fontes_pesquisa": getattr(state, 'fontes_pesquisa', []),
        "texto_apoio": getattr(state, 'texto_apoio', ''),
        "tipo_texto_apoio": getattr(state, 'tipo_texto_apoio', ''),
        "perguntas": getattr(state, 'perguntas', []),
        "padrao_resposta": getattr(state, 'padrao_resposta', ''),
        "quesitos_variaveis": getattr(state, 'quesitos_variaveis', []),
        "questao_final": getattr(state, 'questao_final', None),
        "current_step": state.current_step
    }

def run_selecionar_prompts(state: FlowState):
    logger.info("🔄 Nó: selecionar_prompts")
    # ✅ CORREÇÃO: Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    selecionar_prompts(state=state, log_results=True)
    # ✅ CORREÇÃO: Propagar TODOS os campos necessários
    return {
        "disciplina": state.disciplina,
        "tipo_questao": state.tipo_questao,
        "tipo_peca": state.tipo_peca,
        "execution_id": state.execution_id,
        "tempo_inicio": state.tempo_inicio,
        "prompts": state.prompts,
        "quesitos_fixos_config": state.quesitos_fixos_config,
        "current_step": state.current_step
    }

def run_realizar_pesquisa(state: FlowState):
    logger.info("🔄 Nó: realizar_pesquisa")
    # ✅ CORREÇÃO: Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    realizar_pesquisa(state=state, log_results=True)
    # ✅ CORREÇÃO: Propagar TODOS os campos necessários
    return {
        "disciplina": state.disciplina,
        "tipo_questao": state.tipo_questao,
        "tipo_peca": state.tipo_peca,
        "execution_id": state.execution_id,
        "tempo_inicio": state.tempo_inicio,
        "prompts": state.prompts,
        "quesitos_fixos_config": state.quesitos_fixos_config,
        "contexto_pesquisa": state.contexto_pesquisa,
        "fontes_pesquisa": state.fontes_pesquisa,
        "current_step": state.current_step
    }

def run_gerar_questoes(state: FlowState):
    logger.info("🔄 Nó: gerar_questoes")
    # ✅ CORREÇÃO: Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    gerar_questoes(state=state, log_results=True)
    return {
        "disciplina": state.disciplina,
        "tipo_questao": state.tipo_questao,
        "tipo_peca": state.tipo_peca,
        "execution_id": state.execution_id,
        "tempo_inicio": state.tempo_inicio,
        "prompts": state.prompts,
        "quesitos_fixos_config": state.quesitos_fixos_config,
        "contexto_pesquisa": state.contexto_pesquisa,
        "fontes_pesquisa": state.fontes_pesquisa,
        "texto_apoio": state.texto_apoio,
        "tipo_texto_apoio": state.tipo_texto_apoio,
        "perguntas": state.perguntas,
        "current_step": state.current_step
    }

def run_gerar_resposta(state: FlowState):
    logger.info("🔄 Nó: gerar_resposta")
    # ✅ CORREÇÃO: Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    gerar_resposta(state=state, log_results=True)
    # ✅ CORREÇÃO: Propagar TODOS os campos necessários
    return {
        "disciplina": state.disciplina,
        "tipo_questao": state.tipo_questao,
        "tipo_peca": state.tipo_peca,
        "execution_id": state.execution_id,
        "tempo_inicio": state.tempo_inicio,
        "prompts": state.prompts,
        "quesitos_fixos_config": state.quesitos_fixos_config,
        "contexto_pesquisa": state.contexto_pesquisa,
        "fontes_pesquisa": state.fontes_pesquisa,
        "texto_apoio": state.texto_apoio,
        "tipo_texto_apoio": state.tipo_texto_apoio,
        "perguntas": state.perguntas,
        "padrao_resposta": state.padrao_resposta,
        "current_step": state.current_step
    }

def run_gerar_quesitos(state: FlowState):
    logger.info("🔄 Nó: gerar_quesitos")
    # ✅ CORREÇÃO: Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    gerar_quesitos(state=state, log_results=True)
    # ✅ CORREÇÃO: Propagar TODOS os campos necessários
    return {
        "disciplina": state.disciplina,
        "tipo_questao": state.tipo_questao,
        "tipo_peca": state.tipo_peca,
        "execution_id": state.execution_id,
        "tempo_inicio": state.tempo_inicio,
        "prompts": state.prompts,
        "quesitos_fixos_config": state.quesitos_fixos_config,
        "contexto_pesquisa": state.contexto_pesquisa,
        "fontes_pesquisa": state.fontes_pesquisa,
        "texto_apoio": state.texto_apoio,
        "tipo_texto_apoio": state.tipo_texto_apoio,
        "perguntas": state.perguntas,
        "padrao_resposta": state.padrao_resposta,
        "quesitos_variaveis": state.quesitos_variaveis,
        "current_step": state.current_step
    }

def run_formatar_questao(state: FlowState):
    logger.info("🔄 Nó: formatar_questao")
    # ✅ CORREÇÃO: Converter dict para FlowState se necessário
    if isinstance(state, dict):
        state = FlowState(**state)
    
    formatar_questao(state=state, log_results=True)
    # ✅ CORREÇÃO: Propagar TODOS os campos necessários
    return {
        "disciplina": state.disciplina,
        "tipo_questao": state.tipo_questao,
        "tipo_peca": state.tipo_peca,
        "execution_id": state.execution_id,
        "tempo_inicio": state.tempo_inicio,
        "prompts": state.prompts,
        "quesitos_fixos_config": state.quesitos_fixos_config,
        "contexto_pesquisa": state.contexto_pesquisa,
        "fontes_pesquisa": state.fontes_pesquisa,
        "texto_apoio": state.texto_apoio,
        "tipo_texto_apoio": state.tipo_texto_apoio,
        "perguntas": state.perguntas,
        "padrao_resposta": state.padrao_resposta,
        "quesitos_variaveis": state.quesitos_variaveis,
        "questao_final": state.questao_final,
        "current_step": state.current_step
    }

# ===============================================
# CONSTRUÇÃO E EXECUÇÃO DO GRAFO
# ===============================================

def get_questao_graph():
    """Constrói e compila o grafo de geração de questões."""
    workflow = StateGraph(FlowState)

    # Adicionar os nós ao grafo
    workflow.add_node("carregar_inputs", run_carregar_inputs)
    workflow.add_node("selecionar_prompts", run_selecionar_prompts)
    workflow.add_node("realizar_pesquisa", run_realizar_pesquisa)
    workflow.add_node("gerar_questoes", run_gerar_questoes)
    workflow.add_node("gerar_resposta", run_gerar_resposta)
    workflow.add_node("gerar_quesitos", run_gerar_quesitos)
    workflow.add_node("formatar_questao", run_formatar_questao)

    # Definir as arestas (a sequência de execução)
    workflow.set_entry_point("carregar_inputs")
    workflow.add_edge("carregar_inputs", "selecionar_prompts")
    workflow.add_edge("selecionar_prompts", "realizar_pesquisa")
    workflow.add_edge("realizar_pesquisa", "gerar_questoes")
    workflow.add_edge("gerar_questoes", "gerar_resposta")
    workflow.add_edge("gerar_resposta", "gerar_quesitos")
    workflow.add_edge("gerar_quesitos", "formatar_questao")
    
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

def run_flow(
    disciplina: str = "Direito Civil",
    tipo_questao: str = "padrao",
    tipo_peca: str = None,
) -> FlowResult:
    """
    Função única para execução do fluxo de geração de questões jurídicas.
    
    Esta é a ÚNICA função que deve ser usada em toda a aplicação:
    - run.py
    - api.py
    - testes
    - qualquer outro lugar que execute o fluxo
    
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
        
        # Obter e executar grafo
        app = get_questao_graph()
        
        # Estado inicial com dados do FlowInput
        initial_state = {
            "disciplina": flow_input.disciplina,
            "tipo_questao": flow_input.tipo_questao,
            "tipo_peca": flow_input.tipo_peca,
            
            # Campos que serão preenchidos durante o fluxo
            "prompts_selecionados": {},
            "quesitos_fixos_config": {},  # ✅ NOVO: Para quesitos fixos do YAML
            "prompt_quesitos_variaveis": "",  # ✅ NOVO: Para prompt de quesitos
            "contexto_pesquisa": "",
            "texto_apoio": "",
            "tipo_texto_apoio": "",
            "perguntas": [],
            "padrao_resposta": "",
            "quesitos_variaveis": [],
            "questao_final": None,  # ✅ ADICIONADO: Campo para questão final
            "current_step": "initialized",
            "execution_id": "",
            "tempo_inicio": tempo_inicio,
            "messages": []
        }

        logger.info("⚡ Iniciando execução do grafo LangGraph...")
        final_state = app.invoke(initial_state)

        # Extrair questão final do estado
        questao_final = final_state.get("questao_final")
        logger.info(f"🔍 DEBUG - questao_final encontrada: {questao_final is not None}")
        if not questao_final:
            tempo_execucao = time.time() - tempo_inicio
            return FlowResult(
                status="error",
                tempo_execucao=tempo_execucao,
                error_message="Questão final não foi gerada pelo fluxo",
                error_type="ValueError"
            )

        # Calcular tempo final
        tempo_execucao = time.time() - tempo_inicio

        # ✅ NOVO: Salvar output em JSON para debug
        logger.info("💾 Salvando output em JSON para debug...")
        arquivo_salvo = _salvar_output_json(questao_final, tempo_execucao)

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
        if arquivo_salvo:
            logger.info(f"  💾 Output salvo: {arquivo_salvo}")
        
        return FlowResult(
            status="success",
            questao_gerada=questao_final,
            tempo_execucao=tempo_execucao,
            arquivo_salvo=str(arquivo_salvo)  # ✅ FIXO: Converter Path para string
        )
        
    except Exception as e:
        tempo_execucao = time.time() - tempo_inicio
        
        logger.error(f"❌ ERRO NA EXECUÇÃO DO FLUXO: {e}")
        logger.error(f"❌ Tipo do erro: {type(e).__name__}")
        import traceback
        logger.error(f"❌ Traceback: {traceback.format_exc()}")
        
        return FlowResult(
            status="error",
            tempo_execucao=tempo_execucao,
            error_message=str(e),
            error_type=type(e).__name__
        ) 