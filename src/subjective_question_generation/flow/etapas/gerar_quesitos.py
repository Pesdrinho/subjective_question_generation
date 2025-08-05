"""
Etapa: Gerar Quesitos

Gera quesitos variáveis de avaliação baseados no padrão de resposta.
"""

from loguru import logger
import json
import re

from ...models.schemas import FlowState, QuesitosVariaveisResponse
from ...utils.llms import gemini_flash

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
        if "gerar_quesitos_variaveis" not in prompts:
            raise ValueError("Prompt para geração de quesitos variáveis não encontrado")
        
        # GERAR QUESITOS VARIÁVEIS
        if log_results:
            logger.info("📊 Gerando quesitos variáveis...")
        
        prompt_quesitos = prompts["gerar_quesitos_variaveis"].format(
            disciplina=disciplina,
            padrao_resposta=padrao_resposta,
            numero_perguntas=numero_perguntas,
            numero_quesitos_variaveis=numero_quesitos_variaveis
        )
        
        resultado_quesitos = gemini_flash.invoke(prompt_quesitos)
        quesitos_raw = resultado_quesitos.content.strip()
        
        # Processar resposta usando modelo Pydantic
        quesitos_response = _processar_quesitos_pydantic(quesitos_raw, numero_quesitos_variaveis)
        quesitos_variaveis = [quesito.model_dump() for quesito in quesitos_response.quesitos_variaveis]
        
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
    Processa a resposta usando modelo Pydantic para garantir consistência.
    
    Args:
        quesitos_raw: Resposta bruta do LLM
        expected_count: Número esperado de quesitos
        
    Returns:
        QuesitosVariaveisResponse validado
    """
    try:
        # 1. LIMPEZA INICIAL: Remover markdown e texto extra
        json_str = _extrair_json_limpo(quesitos_raw)
        
        # 2. PARSE JSON
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.error(f"❌ JSON inválido: {e}")
            logger.error(f"🔍 Conteúdo: {json_str[:500]}...")
            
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
            logger.error(f"🔍 Dados: {data}")
            
            # FALLBACK: Criar estrutura básica 
            logger.info("🔄 Criando estrutura básica como fallback...")
            fallback_data = _criar_quesitos_fallback(expected_count)
            quesitos_response = QuesitosVariaveisResponse(**fallback_data)
        
        # 5. VALIDAÇÃO DE CONTAGEM
        if not quesitos_response.validate_count(expected_count):
            logger.warning(f"⚠️ Número de quesitos incorreto: {len(quesitos_response.quesitos_variaveis)} != {expected_count}")
            # Ajustar para o número esperado
            if len(quesitos_response.quesitos_variaveis) > expected_count:
                quesitos_response.quesitos_variaveis = quesitos_response.quesitos_variaveis[:expected_count]
            elif len(quesitos_response.quesitos_variaveis) < expected_count:
                # Duplicar o último quesito se necessário (fallback)
                while len(quesitos_response.quesitos_variaveis) < expected_count:
                    if quesitos_response.quesitos_variaveis:
                        ultimo = quesitos_response.quesitos_variaveis[-1]
                        quesitos_response.quesitos_variaveis.append(ultimo)
                    else:
                        raise ValueError("Nenhum quesito foi gerado")
        
        logger.info(f"✅ Quesitos validados: {len(quesitos_response.quesitos_variaveis)} itens")
        return quesitos_response
        
    except Exception as e:
        logger.error(f"❌ Erro no processamento Pydantic: {e}")
        # FALLBACK FINAL: Criar estrutura básica garantida
        logger.info("🔄 Usando fallback final com estrutura garantida...")
        fallback_data = _criar_quesitos_fallback(expected_count)
        return QuesitosVariaveisResponse(**fallback_data)

def _normalizar_estrutura_quesitos(data: dict) -> dict:
    """
    Normaliza diferentes estruturas de JSON para o formato esperado.
    
    Args:
        data: Dados JSON originais
        
    Returns:
        Dados normalizados para o schema esperado
    """
    if "quesitos_variaveis" not in data:
        return data
    
    quesitos_normalizados = []
    
    for quesito in data["quesitos_variaveis"]:
        quesito_normalizado = {}
        
        # Garantir campo 'nome'
        quesito_normalizado["nome"] = quesito.get("nome", "Quesito Variável")
        
        # Lidar com diferentes estruturas de conceitos
        if "conceito_0" in quesito:
            # Estrutura já está correta
            for i in range(5):
                quesito_normalizado[f"conceito_{i}"] = quesito.get(f"conceito_{i}", f"Conceito {i}")
        elif "conceitos" in quesito:
            # Estrutura com array de conceitos
            conceitos = quesito["conceitos"]
            if isinstance(conceitos, list):
                for i in range(5):
                    if i < len(conceitos):
                        if isinstance(conceitos[i], dict):
                            quesito_normalizado[f"conceito_{i}"] = conceitos[i].get("descricao", f"Conceito {i}")
                        else:
                            quesito_normalizado[f"conceito_{i}"] = str(conceitos[i])
                    else:
                        quesito_normalizado[f"conceito_{i}"] = f"Conceito {i}"
        else:
            # Estrutura desconhecida - criar padrão
            for i in range(5):
                quesito_normalizado[f"conceito_{i}"] = f"Conceito {i} para {quesito_normalizado['nome']}"
        
        quesitos_normalizados.append(quesito_normalizado)
    
    return {"quesitos_variaveis": quesitos_normalizados}

def _criar_quesitos_fallback(count: int) -> dict:
    """
    Cria estrutura básica de quesitos como fallback.
    
    Args:
        count: Número de quesitos a criar
        
    Returns:
        Estrutura básica de quesitos
    """
    quesitos_basicos = [
        "Estratégia Processual e Timing Adequado",
        "Análise de Legitimidade e Interesse Processual",
        "Formulação Técnica de Pedidos e Causa de Pedir", 
        "Fundamentação Legal e Doutrinária",
        "Técnica de Peticionamento e Capacidade Persuasiva",
        "Análise de Tutela de Urgência",
        "Aspectos Procedimentais e de Competência",
        "Documentação e Aspectos Probatórios"
    ]
    
    quesitos_variaveis = []
    
    for i in range(count):
        nome = quesitos_basicos[i % len(quesitos_basicos)]
        quesito = {
            "nome": nome,
            "conceito_0": f"Inadequado: {nome} não atende aos requisitos básicos",
            "conceito_1": f"Limitado: {nome} atende parcialmente aos requisitos", 
            "conceito_2": f"Adequado: {nome} atende satisfatoriamente aos requisitos",
            "conceito_3": f"Bom: {nome} atende bem aos requisitos com qualidade",
            "conceito_4": f"Excelente: {nome} atende excepcionalmente aos requisitos"
        }
        quesitos_variaveis.append(quesito)
    
    return {"quesitos_variaveis": quesitos_variaveis}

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
    
    # Encontrar JSON usando regex
    json_pattern = r'\{.*?"quesitos_variaveis".*?\].*?\}'
    match = re.search(json_pattern, text, re.DOTALL)
    if match:
        text = match.group()
    
    # Limpar quebras de linha e espaços extras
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