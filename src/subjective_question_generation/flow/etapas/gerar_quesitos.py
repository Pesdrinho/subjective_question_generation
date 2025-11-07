"""
Etapa: Gerar Quesitos

Gera quesitos variáveis de avaliação baseados no padrão de resposta.
"""

from loguru import logger
import json
import re

from ...models.schemas import FlowState, QuesitosVariaveisResponse
from ...utils.llms import gemini_flash
from ...utils.prompt_templates import (
    criar_prompt_quesitos_variaveis,
    formatar_prompt_com_validacao
)

def gerar_quesitos(state: FlowState, log_results: bool = True) -> None:
    """
    Gera quesitos variáveis de avaliação baseados no padrão de resposta.
    
    Args:
        state: Estado do fluxo LangGraph
        log_results: Se deve fazer log dos resultados
    """
    
    if log_results:
        logger.info("🔄 ETAPA: Gerar Quesitos")
    
    try:
        # Obter dados necessários do state
        tipo_questao = state.tipo_questao
        tipo_peca = state.tipo_peca
        disciplina = state.disciplina
        padrao_resposta = state.padrao_resposta
        prompts = state.prompts or {}
        
        # Obter valores das variáveis dos prompts para interpolação
        numero_perguntas, numero_quesitos_variaveis = _obter_variaveis_yaml(tipo_questao, tipo_peca)
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            logger.info(f"  📋 Tipo Questão: {tipo_questao.value}")
            logger.info(f"  📚 Disciplina: {disciplina}")
            logger.info(f"  📋 Padrão resposta: {len(padrao_resposta)} chars")
            logger.info(f"  📊 Número perguntas: {numero_perguntas}")
            logger.info(f"  📊 Número quesitos variáveis: {numero_quesitos_variaveis}")
        
        # Verificar se temos o prompt necessário
        if log_results:
            logger.info(f"📋 Prompts disponíveis: {list(prompts.keys())}")
            
        prompt_key = "gerar_quesitos_variaveis"
        prompt_found = None
        
        # Primeiro tentar chave exata
        if prompt_key in prompts:
            prompt_found = prompts[prompt_key]
        else:
            # ✅ BUSCA ROBUSTA: Procurar por chaves similares limpando formatação
            for key in prompts.keys():
                clean_key = key.strip().replace('\n', '').replace('\r', '').strip('"').strip("'")
                if clean_key == prompt_key:
                    prompt_found = prompts[key]
                    logger.info(f"🔧 Chave malformada encontrada e corrigida: '{key}' -> '{prompt_key}'")
                    break
        
        if not prompt_found:
            logger.error(f"❌ Chaves disponíveis nos prompts: {list(prompts.keys())}")
            raise ValueError("Prompt para geração de quesitos variáveis não encontrado")
        
        # GERAR QUESITOS VARIÁVEIS
        if log_results:
            logger.info("📊 Gerando quesitos variáveis...")
        
        # Criar PromptTemplate e formatar com validação
        template_quesitos = criar_prompt_quesitos_variaveis(prompt_found)
        variaveis_quesitos = {
            "disciplina": disciplina,
            "padrao_resposta": padrao_resposta,
            "numero_perguntas": numero_perguntas,
            "numero_quesitos_variaveis": numero_quesitos_variaveis
        }
        prompt_quesitos = formatar_prompt_com_validacao(
            template_quesitos,
            variaveis_quesitos,
            "gerar_quesitos_variaveis"
        )
        
        resultado_quesitos = gemini_flash.invoke(prompt_quesitos)
        quesitos_raw = resultado_quesitos.content.strip()
        
        # Processar resposta usando modelo Pydantic
        quesitos_response = _processar_quesitos_pydantic(quesitos_raw, numero_quesitos_variaveis)
        # Se os itens já são dicts, não tente usar model_dump
        if hasattr(quesitos_response.quesitos_especificos[0], "model_dump"):
            quesitos_variaveis = [quesito.model_dump() for quesito in quesitos_response.quesitos_especificos]
        else:
            quesitos_variaveis = list(quesitos_response.quesitos_especificos)
        
        if log_results:
            logger.info(f"✅ {len(quesitos_variaveis)} quesitos variáveis gerados e validados")
        
        # Salvar no estado
        state.quesitos_variaveis = quesitos_variaveis
        state.current_step = "quesitos_generated"
        
        if log_results:
            logger.info("✅ SAÍDA: Quesitos gerados com sucesso")
            logger.info(f"  📊 Quesitos variáveis: {len(quesitos_variaveis)} itens")
            for i, quesito in enumerate(quesitos_variaveis, 1):
                nome = quesito.get("nome", "Sem nome")
                logger.info(f"    {i}. {nome}")
            logger.info(f"  📊 Current Step: {state.current_step}")
        
        # ✅ FUNÇÃO NÃO RETORNA NADA - MODIFICA O STATE DIRETAMENTE
        
    except Exception as e:
        logger.error(f"❌ Erro ao gerar quesitos: {e}")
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

def _processar_quesitos_pydantic(quesitos_raw: str, expected_count: int) -> QuesitosVariaveisResponse:
    """
    Processa quesitos usando Pydantic com fallbacks robustos.
    
    Args:
        quesitos_raw: JSON bruto do LLM
        expected_count: Número esperado de quesitos
        
    Returns:
        QuesitosVariaveisResponse validado
    """
    try:
        # 1. LIMPEZA INICIAL: Remover markdown e texto extra
        json_str = _extrair_json_limpo(quesitos_raw)
        
        # ✅ LOG DETALHADO PARA DIAGNÓSTICO
        logger.debug(f"🔍 JSON original (primeiros 500 chars): {quesitos_raw[:500]}...")
        logger.debug(f"🔍 JSON limpo: {json_str[:500]}...")
        
        # 2. PARSE JSON
        try:
            data = json.loads(json_str)
            logger.debug(f"🔍 Chaves encontradas no JSON: {list(data.keys())}")
        except json.JSONDecodeError as e:
            logger.error(f"❌ JSON inválido: {e}")
            logger.error(f"🔍 Conteúdo problemático: {json_str[:500]}...")
            
            # FALLBACK: Tentar criar JSON básico baseado na estrutura esperada
            logger.info("🔄 Tentando fallback com estrutura básica...")
            data = _criar_quesitos_fallback(expected_count)
        
        # 3. NORMALIZAR DADOS SE NECESSÁRIO
        data = _normalizar_estrutura_quesitos(data)
        
        # 4. VALIDAÇÃO PYDANTIC
        try:
            quesitos_response = QuesitosVariaveisResponse(**data)
        except Exception as e:
            logger.error(f"❌ Validação Pydantic falhou: {e}")
            logger.error(f"🔍 Dados para validação: {data}")
            
            # FALLBACK: Criar estrutura básica 
            logger.info("🔄 Criando estrutura básica como fallback...")
            fallback_data = _criar_quesitos_fallback(expected_count)
            quesitos_response = QuesitosVariaveisResponse(**fallback_data)
        
        # 5. VALIDAÇÃO DE CONTAGEM
        if not quesitos_response.validate_count(expected_count):
            logger.warning(f"⚠️ Número de quesitos incorreto: {len(quesitos_response.quesitos_especificos)} != {expected_count}")
            # Ajustar para o número esperado
            if len(quesitos_response.quesitos_especificos) > expected_count:
                quesitos_response.quesitos_especificos = quesitos_response.quesitos_especificos[:expected_count]
            elif len(quesitos_response.quesitos_especificos) < expected_count:
                # Duplicar o último quesito se necessário (fallback)
                while len(quesitos_response.quesitos_especificos) < expected_count:
                    if quesitos_response.quesitos_especificos:
                        ultimo = quesitos_response.quesitos_especificos[-1]
                        quesitos_response.quesitos_especificos.append(ultimo)
                    else:
                        raise ValueError("Nenhum quesito foi gerado")
        
        logger.info(f"✅ Quesitos validados: {len(quesitos_response.quesitos_especificos)} itens")
        return quesitos_response
        
    except Exception as e:
        logger.error(f"❌ Erro no processamento Pydantic: {e}")
        # ✅ LOG DETALHADO DO ERRO
        import traceback
        logger.error(f"❌ Traceback completo: {traceback.format_exc()}")
        
        # FALLBACK FINAL: Criar estrutura básica garantida
        logger.info("🔄 Usando fallback final com estrutura garantida...")
        fallback_data = _criar_quesitos_fallback(expected_count)
        return QuesitosVariaveisResponse(**fallback_data)

def _normalizar_estrutura_quesitos(data: dict) -> dict:
    """
    Normaliza diferentes estruturas de JSON para o formato esperado.
    """
    # Se já tem a estrutura correta, retornar
    if "quesitos_especificos" in data:
        return data
    
    # Se tem a estrutura antiga, converter
    # ✅ CORREÇÃO: Verificar chaves com limpeza
    quesitos_variaveis_key = None
    for key in data.keys():
        # Limpar chave de quebras de linha e aspas extras
        clean_key = key.strip().strip('"').strip("'").replace('\n', '').replace('\r', '')
        if clean_key == "quesitos_variaveis":
            quesitos_variaveis_key = key
            break
    
    if quesitos_variaveis_key:
        especificos = []
        for quesito in data[quesitos_variaveis_key]:
            if isinstance(quesito, dict):
                if "nome" in quesito:
                    # Estrutura antiga QuesitoPergunta
                    especifico = {
                        "quesito_variavel": quesito.get("nome", ""),
                        "criterios": {
                            "conceito_0": quesito.get("conceito_0", ""),
                            "conceito_1": quesito.get("conceito_1", ""),
                            "conceito_2": quesito.get("conceito_2", ""),
                            "conceito_3": quesito.get("conceito_3", ""),
                            "conceito_4": quesito.get("conceito_4", "")
                        }
                    }
                    especificos.append(especifico)
        return {"quesitos_especificos": especificos}
    
    # Se não tem estrutura reconhecida, retornar como está
    return data


def _criar_quesitos_fallback(expected_count: int) -> dict:
    """
    Cria estrutura de quesitos de fallback quando o parsing falha.
    """
    quesitos_especificos = []
    
    nomes_padrao = [
        "Estratégia Processual",
        "Fundamentação Legal", 
        "Técnica de Argumentação",
        "Análise de Competência",
        "Formulação de Pedidos",
        "Aspectos Procedimentais",
        "Documentação Probatória",
        "Capacidade Persuasiva"
    ]
    
    for i in range(expected_count):
        nome = nomes_padrao[i] if i < len(nomes_padrao) else f"Quesito {i+1}"
        
        quesito_especifico = {
            "quesito_variavel": nome,
            "criterios": {
                "conceito_0": f"Nível mais baixo: {nome} apresenta falhas grotescas ou ausência total",
                "conceito_1": f"Nível intermediário: {nome} com falhas de estrutura ou lógica",
                "conceito_2": f"Nível médio: {nome} com falhas de estrutura ou lógica",
                "conceito_3": f"Nível alto: {nome} demonstrando excelente conhecimento e domínio técnico",
                "conceito_4": f"Nível excelente: {nome} demonstrando conhecimento avançado e domínio técnico"
            }
        }
        quesitos_especificos.append(quesito_especifico)
    
    return {"quesitos_especificos": quesitos_especificos}


def _extrair_json_limpo(text: str) -> str:
    """
    Extrai JSON limpo da resposta do LLM, removendo markdown e texto extra.
    
    Args:
        text: Texto bruto da resposta
        
    Returns:
        JSON limpo como string
    """
    # Remover markdown JSON
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]
    
    # ✅ CORREÇÃO: Primeiro tentar encontrar JSON com quesitos_variaveis
    json_pattern_variaveis = r'\{.*?"quesitos_variaveis".*?\].*?\}'
    match = re.search(json_pattern_variaveis, text, re.DOTALL)
    if match:
        text = match.group()
    else:
        # Fallback: Tentar com quesitos_especificos
        json_pattern_especificos = r'\{.*?"quesitos_especificos".*?\].*?\}'
        match = re.search(json_pattern_especificos, text, re.DOTALL)
        if match:
            text = match.group()
    
    # ✅ NOVA LIMPEZA: Remover quebras de linha problemáticas dentro de chaves
    # Corrigir problema comum de formatação onde chaves ficam malformadas
    # Corrigir padrões como '\n  "quesitos_variaveis"' para '"quesitos_variaveis"'
    text = re.sub(r'([{\s,])\s*\n\s*"', r'\1"', text)
    
    # Limpar quebras de linha e espaços extras entre tokens
    text = re.sub(r'\s+', ' ', text.strip())
    
    # Garantir que comece e termine corretamente
    text = text.strip()
    if not text.startswith('{'):
        # Procurar o primeiro {
        start = text.find('{')
        if start != -1:
            text = text[start:]
    
    if not text.endswith('}'):
        # Procurar o último }
        end = text.rfind('}')
        if end != -1:
            text = text[:end+1]
    
    return text 