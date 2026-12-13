"""
Formatador determinístico para questões jurídicas.
Converte dados gerados em QuestaoJuridica estruturada.
"""

import hashlib
import time
from typing import Any, Dict, List

from loguru import logger

from ..models.schemas import QuesitoPergunta, QuestaoJuridica, TipoPeca, TipoQuestao
from ..question_config.quesitos_loader import obter_quesitos_para_formatacao


def formatar_questao_juridica_deterministicamente(
    disciplina: str,
    tipo_questao: TipoQuestao, 
    tipo_peca: TipoPeca,
    texto_apoio: str,
    perguntas: List[str],
    padrao_resposta: str,
    quesitos_variaveis: List[Dict[str, Any]],
    quesitos_fixos_config: Dict[str, Any],
    tempo_geracao: float,
    referencias_rag: List[Dict[str, Any]] | None = None,
    evidencias_auditoria: Dict[str, Any] | None = None,
    explicacao_espelho: str | None = None,
) -> QuestaoJuridica:
    """
    Formata uma questão jurídica de forma determinística.
    
    Args:
        disciplina: Disciplina jurídica
        tipo_questao: Tipo da questão
        tipo_peca: Tipo de peça (se aplicável)
        texto_apoio: Texto de apoio gerado
        perguntas: Lista de perguntas
        padrao_resposta: Padrão de resposta
        quesitos_variaveis: Quesitos variáveis gerados
        quesitos_fixos_config: Configuração dos quesitos fixos
        tempo_geracao: Tempo de geração
        
    Returns:
        QuestaoJuridica formatada
    """
    logger.info("🔧 FORMATADOR: Iniciando formatação determinística")
    
    try:
        # Gerar ID determinístico
        id_questao = _gerar_id_deterministico(disciplina, tipo_questao, tipo_peca)
        
        # Obter quesitos formatados
        quesitos_fixos, quesitos_especificos = obter_quesitos_para_formatacao(
            quesitos_fixos_config, quesitos_variaveis, tipo_questao, tipo_peca
        )
        
        # Extrair tópicos de avaliação
        topicos_avaliacao = _extrair_topicos_avaliacao(quesitos_especificos)
        
        # Criar questão jurídica
        questao = QuestaoJuridica(
            id_questao=id_questao,
            disciplina=disciplina,
            tipo_questao=tipo_questao,
            tipo_peca=tipo_peca,
            texto_apoio=texto_apoio,
            tipo_texto_apoio="caso_juridico",
            perguntas=perguntas,
            padrao_resposta=padrao_resposta,
            explicacao_espelho=explicacao_espelho,
            topicos_avaliacao=topicos_avaliacao,
            quesitos_fixos=quesitos_fixos,
            quesitos_especificos=quesitos_especificos,
            referencias_rag=referencias_rag or [],
            evidencias_auditoria=evidencias_auditoria,
            tempo_geracao_segundos=tempo_geracao,
            timestamp_criacao=int(time.time())
        )
        
        logger.info("✅ FORMATADOR: Questão jurídica formatada com sucesso")
        logger.info(f"  🆔 ID: {id_questao}")
        logger.info(f"  📊 Quesitos fixos: {len(quesitos_fixos)} itens")
        logger.info(f"  📋 Quesitos específicos: {len(quesitos_especificos)}")
        logger.info(f"  📝 Tópicos avaliação: {len(topicos_avaliacao)}")
        
        return questao
        
    except Exception as e:
        logger.error(f"❌ FORMATADOR: Erro na formatação: {e}")
        raise


def _gerar_id_deterministico(disciplina: str, tipo_questao: TipoQuestao, tipo_peca: TipoPeca = None) -> str:
    """
    Gera ID determinístico para a questão.
    
    Args:
        disciplina: Nome da disciplina
        tipo_questao: Tipo da questão
        tipo_peca: Tipo de peça (opcional)
        
    Returns:
        ID único e determinístico
    """
    # Criar string base
    base_string = f"{disciplina}_{tipo_questao.value}"
    if tipo_peca:
        base_string += f"_{tipo_peca.value}"
    
    # Gerar hash
    hash_obj = hashlib.md5(base_string.encode())
    hash_short = hash_obj.hexdigest()[:12]
    
    # Adicionar timestamp
    timestamp = int(time.time())
    id_questao = f"questao_{tipo_questao.value}_{hash_short}_{timestamp}"
    
    logger.debug(f"🆔 ID gerado: {id_questao}")
    return id_questao


def _extrair_topicos_avaliacao(quesitos_especificos: List[QuesitoPergunta]) -> List[str]:
    """
    Extrai tópicos de avaliação a partir dos quesitos específicos.
    
    Args:
        quesitos_especificos: Lista de quesitos específicos
        
    Returns:
        Lista de tópicos de avaliação
    """
    topicos = []
    
    for quesito in quesitos_especificos:
        if quesito.nome:
            topicos.append(quesito.nome)
    
    # Adicionar tópicos fixos padrão
    topicos_fixos = [
        "Argumentação Jurídica",
        "Raciocínio Lógico",
        "Comunicação Escrita",
        "Precisão Técnica",
        "Capacidade de Síntese"
    ]
    
    # Combinar tópicos específicos com fixos
    topicos.extend(topicos_fixos)
    
    # Remover duplicatas preservando ordem
    topicos_unicos = []
    for topico in topicos:
        if topico not in topicos_unicos:
            topicos_unicos.append(topico)
    
    logger.debug(f"📋 {len(topicos_unicos)} tópicos de avaliação extraídos")
    return topicos_unicos


def formatar_questao_simples(questao_gerada: QuestaoJuridica) -> Dict[str, Any]:
    """
    Converte QuestaoJuridica para dicionário simples.
    
    Args:
        questao_gerada: Questão formatada
        
    Returns:
        Dicionário com estrutura simplificada
    """
    return {
        "id": questao_gerada.id_questao,
        "disciplina": questao_gerada.disciplina,
        "tipo": questao_gerada.tipo_questao.value,
        "texto_apoio": questao_gerada.texto_apoio,
        "perguntas": questao_gerada.perguntas,
        "padrao_resposta": questao_gerada.padrao_resposta,
        "quesitos_fixos": [
            {
                "nome": q.nome,
                "conceitos": {
                    **({} if q.nao_aplica is None else {"nao_aplica": q.nao_aplica}),
                    "conceito_0": q.conceito_0,
                    "conceito_1": q.conceito_1,
                    "conceito_2": q.conceito_2,
                    "conceito_3": q.conceito_3,
                    "conceito_4": q.conceito_4
                }
            }
            for q in questao_gerada.quesitos_fixos
        ],
        "quesitos_variaveis": [
            {
                "nome": q.nome,
                "conceitos": {
                    "conceito_0": q.conceito_0,
                    "conceito_1": q.conceito_1,
                    "conceito_2": q.conceito_2,
                    "conceito_3": q.conceito_3,
                    "conceito_4": q.conceito_4
                }
            }
            for q in questao_gerada.quesitos_especificos
        ],
        "tempo_geracao": questao_gerada.tempo_geracao_segundos
    }