"""
Etapa: Gerar Questões

Gera o texto de apoio e perguntas estruturadas usando os prompts selecionados.
"""

from loguru import logger
from typing import List, Dict, Any

from ...models.schemas import FlowState
from ...utils.llms import gemini_flash
from ...utils.prompt_templates import (
    criar_prompt_texto_apoio,
    criar_prompt_perguntas,
    formatar_prompt_com_validacao
)

def gerar_questoes(state: FlowState, log_results: bool = True) -> None:
    """
    Gera texto de apoio e perguntas estruturadas baseadas nos prompts selecionados.
    
    Args:
        state: Estado do fluxo LangGraph
        log_results: Se deve fazer log dos resultados
    """
    
    if log_results:
        logger.info("🔄 ETAPA: Gerar Questões")
    
    try:
        # Obter dados necessários do state
        disciplina = state.disciplina
        tipo_questao = state.tipo_questao
        tipo_peca = state.tipo_peca
        prompts = state.prompts or {}
        
        # Obter valores das variáveis dos prompts para interpolação
        numero_perguntas, numero_quesitos_variaveis = _obter_variaveis_yaml(tipo_questao, tipo_peca)
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            logger.info(f"  📚 Disciplina: {disciplina}")
            logger.info(f"  📋 Tipo Questão: {tipo_questao.value}")
            logger.info(f"  📋 Prompts disponíveis: {list(prompts.keys())}")
            logger.info(f"  📊 Número perguntas: {numero_perguntas}")
            logger.info(f"  📊 Número quesitos variáveis: {numero_quesitos_variaveis}")
        
        # Verificar se temos os prompts necessários
        if "gerar_texto_apoio" not in prompts or "gerar_perguntas" not in prompts:
            raise ValueError("Prompts essenciais não encontrados: gerar_texto_apoio, gerar_perguntas")
        
        # 1. GERAR TEXTO DE APOIO
        if log_results:
            logger.info("📝 Gerando texto de apoio...")
        
        # Criar PromptTemplate e formatar com validação
        template_texto_apoio = criar_prompt_texto_apoio(prompts["gerar_texto_apoio"])
        variaveis_texto_apoio = {
            "disciplina": disciplina,
            "numero_perguntas": numero_perguntas,
            "numero_quesitos_variaveis": numero_quesitos_variaveis
        }
        prompt_texto_apoio = formatar_prompt_com_validacao(
            template_texto_apoio,
            variaveis_texto_apoio,
            "gerar_texto_apoio"
        )
        
        resultado_texto = gemini_flash.invoke(prompt_texto_apoio)
        texto_apoio = resultado_texto.content.strip()
        tipo_texto_apoio = "caso_juridico"
        
        if log_results:
            logger.info(f"✅ Texto de apoio gerado: {len(texto_apoio)} caracteres")
        
        # 2. GERAR PERGUNTAS
        if log_results:
            logger.info("❓ Gerando perguntas estruturadas...")
        
        # Criar PromptTemplate e formatar com validação
        template_perguntas = criar_prompt_perguntas(prompts["gerar_perguntas"])
        variaveis_perguntas = {
            "disciplina": disciplina,
            "texto_apoio": texto_apoio,
            "numero_perguntas": numero_perguntas,
            "numero_quesitos_variaveis": numero_quesitos_variaveis
        }
        prompt_perguntas = formatar_prompt_com_validacao(
            template_perguntas,
            variaveis_perguntas,
            "gerar_perguntas"
        )
        
        resultado_perguntas = gemini_flash.invoke(prompt_perguntas)
        perguntas_raw = resultado_perguntas.content.strip()
        
        # Processar perguntas (assumindo formato de lista numerada)
        perguntas = _processar_perguntas(perguntas_raw)
        
        if log_results:
            logger.info(f"✅ {len(perguntas)} perguntas geradas")
        
        # Salvar no estado
        state.texto_apoio = texto_apoio
        state.tipo_texto_apoio = tipo_texto_apoio
        state.perguntas = perguntas
        state.current_step = "questions_generated"
        
        if log_results:
            logger.info("✅ SAÍDA: Questões geradas com sucesso")
            logger.info(f"  📝 Texto apoio: {len(texto_apoio)} chars")
            logger.info(f"  ❓ Perguntas: {len(perguntas)} itens")
            for i, pergunta in enumerate(perguntas, 1):
                preview = pergunta[:80] + "..." if len(pergunta) > 80 else pergunta
                logger.info(f"    {i}. {preview}")
            logger.info(f"  📊 Current Step: {state.current_step}")
        
        # ✅ FUNÇÃO NÃO RETORNA NADA - MODIFICA O STATE DIRETAMENTE
        
    except Exception as e:
        logger.error(f"❌ Erro ao gerar questões: {e}")
        raise

def _obter_variaveis_yaml(tipo_questao, tipo_peca=None):
    """
    Obtém as variáveis numero_perguntas e numero_quesitos_variaveis do YAML.
    
    Args:
        tipo_questao: Tipo da questão
        tipo_peca: Tipo da peça (opcional)
        
    Returns:
        Tuple com (numero_perguntas, numero_quesitos_variaveis)
    """
    from ...question_config.prompt_selector import prompt_selector
    import yaml
    
    # Obter caminho do arquivo de prompts
    prompts_path = prompt_selector._obter_caminho_prompts(tipo_questao, tipo_peca)
    
    # Carregar dados YAML
    prompts_data = prompt_selector._carregar_yaml(prompts_path)
    
    numero_perguntas = prompts_data.get("numero_perguntas", 1)
    numero_quesitos_variaveis = prompts_data.get("numero_quesitos_variaveis", 2)
    
    return numero_perguntas, numero_quesitos_variaveis

def _processar_perguntas(perguntas_raw: str) -> List[str]:
    """
    Processa o texto bruto de perguntas para extrair lista limpa.
    
    Args:
        perguntas_raw: Texto bruto com perguntas
        
    Returns:
        Lista de perguntas processadas
    """
    import re
    
    # Dividir por linhas e limpar
    linhas = perguntas_raw.split('\n')
    perguntas = []
    
    for linha in linhas:
        linha = linha.strip()
        if not linha:
            continue
            
        # Remover numeração (1., 2., etc.)
        linha_limpa = re.sub(r'^\d+\.\s*', '', linha)
        
        # Remover marcadores (-,*, etc.)
        linha_limpa = re.sub(r'^[-*]\s*', '', linha_limpa)
        
        if linha_limpa and len(linha_limpa) > 10:  # Filtrar linhas muito curtas
            perguntas.append(linha_limpa)
    
    return perguntas 