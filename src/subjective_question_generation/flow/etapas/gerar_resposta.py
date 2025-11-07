"""
Etapa: Gerar Resposta

Gera padrão de resposta baseado no texto de apoio e perguntas.
"""

from loguru import logger

from ...models.schemas import FlowState
from ...utils.llms import gemini_flash
from ...utils.prompt_templates import (
    criar_prompt_padrao_resposta,
    formatar_prompt_com_validacao
)

def gerar_resposta(state: FlowState, log_results: bool = True) -> None:
    """
    Gera padrão de resposta baseado nas questões geradas e contexto.
    
    Args:
        state: Estado do fluxo LangGraph
        log_results: Se deve fazer log dos resultados
    """
    
    if log_results:
        logger.info("🔄 ETAPA: Gerar Resposta")
    
    try:
        # Obter dados necessários do state
        disciplina = state.disciplina
        tipo_questao = state.tipo_questao
        tipo_peca = state.tipo_peca
        texto_apoio = state.texto_apoio
        perguntas = state.perguntas
        prompts = state.prompts or {}
        
        # Obter valores das variáveis dos prompts para interpolação
        numero_perguntas, numero_quesitos_variaveis = _obter_variaveis_yaml(tipo_questao, tipo_peca)
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            logger.info(f"  📚 Disciplina: {disciplina}")
            logger.info(f"  📋 Tipo Questão: {tipo_questao.value}")
            logger.info(f"  📝 Texto apoio: {len(texto_apoio)} chars")
            logger.info(f"  ❓ Perguntas: {len(perguntas)} itens")
            logger.info(f"  📊 Número perguntas: {numero_perguntas}")
            logger.info(f"  📊 Número quesitos variáveis: {numero_quesitos_variaveis}")
        
        # Verificar se temos o prompt necessário
        if "gerar_padrao_resposta" not in prompts and padrao_resposta is None:
            raise ValueError("Prompt para geração de padrão de resposta não encontrado")
        
        # Construir contexto das perguntas
        perguntas_texto = "\n".join([f"{i+1}. {p}" for i, p in enumerate(perguntas)])
        
        # GERAR PADRÃO DE RESPOSTA
        if log_results:
            logger.info("📋 Gerando padrão de resposta...")
        
        # Criar PromptTemplate e formatar com validação
        template_resposta = criar_prompt_padrao_resposta(prompts["gerar_padrao_resposta"])
        variaveis_resposta = {
            "disciplina": disciplina,
            "texto_apoio": texto_apoio,
            "perguntas": perguntas_texto,
            "numero_perguntas": numero_perguntas,
            "numero_quesitos_variaveis": numero_quesitos_variaveis
        }
        prompt_resposta = formatar_prompt_com_validacao(
            template_resposta,
            variaveis_resposta,
            "gerar_padrao_resposta"
        )
        
        resultado_resposta = gemini_flash.invoke(prompt_resposta)
        padrao_resposta = resultado_resposta.content.strip()
        
        if log_results:
            logger.info(f"✅ Padrão de resposta gerado: {len(padrao_resposta)} caracteres")
        
        # Salvar no estado
        state.padrao_resposta = padrao_resposta
        state.current_step = "answer_generated"
        
        if log_results:
            logger.info("✅ SAÍDA: Padrão de resposta gerado com sucesso")
            logger.info(f"  📋 Padrão resposta: {len(padrao_resposta)} chars")
            preview = padrao_resposta[:200] + "..." if len(padrao_resposta) > 200 else padrao_resposta
            logger.info(f"  📖 Preview: {preview}")
            logger.info(f"  📊 Current Step: {state.current_step}")
        
        
    except Exception as e:
        logger.error(f"❌ Erro ao gerar resposta: {e}")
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
    
    # Obter caminho do arquivo de prompts
    prompts_path = prompt_selector._obter_caminho_prompts(tipo_questao, tipo_peca)
    
    # Carregar dados YAML
    prompts_data = prompt_selector._carregar_yaml(prompts_path)
    
    numero_perguntas = prompts_data.get("numero_perguntas", 1)
    numero_quesitos_variaveis = prompts_data.get("numero_quesitos_variaveis", 2)
    
    return numero_perguntas, numero_quesitos_variaveis 