"""
Carregador modular de quesitos para questões jurídicas.

Este módulo substitui o quesitos_constantes.py, carregando quesitos
de forma modular baseado nas configurações YAML por tipo de questão.
"""

from typing import List, Tuple
import logging

try:
    from ..models.base import QuesitoCriterio, QuesitosFixos, QuesitoPergunta, TipoQuestao, TipoPeca
except ImportError:
    from models.base import QuesitoCriterio, QuesitosFixos, QuesitoPergunta, TipoQuestao, TipoPeca
from .prompt_selector import prompt_selector

# Configurar logger
logger = logging.getLogger(__name__)

def criar_quesito_criterio_from_dict(criterios_dict: dict) -> QuesitoCriterio:
    """
    Cria um QuesitoCriterio a partir de um dicionário.
    
    Args:
        criterios_dict: Dicionário com os conceitos (conceito_0, conceito_1, etc.)
        
    Returns:
        QuesitoCriterio configurado
    """
    logger.debug(f"🔍 Criando QuesitoCriterio a partir de: {list(criterios_dict.keys())}")
    
    criterio = QuesitoCriterio(
        conceito_0=criterios_dict.get("conceito_0", ""),
        conceito_1=criterios_dict.get("conceito_1", ""),
        conceito_2=criterios_dict.get("conceito_2", ""),
        conceito_3=criterios_dict.get("conceito_3"),
        conceito_4=criterios_dict.get("conceito_4")
    )
    
    logger.debug("✅ QuesitoCriterio criado com sucesso")
    return criterio

def criar_quesitos_fixos_from_dict(quesitos_dict: dict) -> QuesitosFixos:
    """
    Cria QuesitosFixos a partir de um dicionário.
    
    Args:
        quesitos_dict: Dicionário com os quesitos fixos
        
    Returns:
        QuesitosFixos configurado
    """
    logger.info(f"📝 Criando QuesitosFixos a partir de: {list(quesitos_dict.keys())}")
    
    quesitos = QuesitosFixos(
        argumentacao=criar_quesito_criterio_from_dict(quesitos_dict.get("argumentacao", {})),
        raciocinio=criar_quesito_criterio_from_dict(quesitos_dict.get("raciocinio", {})),
        comunicacao=criar_quesito_criterio_from_dict(quesitos_dict.get("comunicacao", {})),
        vernaculo=criar_quesito_criterio_from_dict(quesitos_dict.get("vernaculo", {})),
        linguagem_juridica=criar_quesito_criterio_from_dict(quesitos_dict.get("linguagem_juridica", {}))
    )
    
    logger.info("✅ QuesitosFixos criados com sucesso")
    return quesitos

def criar_quesitos_especificos_from_list(quesitos_list: list) -> List[QuesitoPergunta]:
    """
    Cria lista de QuesitoPergunta a partir de uma lista de dicionários.
    
    Args:
        quesitos_list: Lista de dicionários com quesitos específicos
        
    Returns:
        Lista de QuesitoPergunta configurados
    """
    logger.info(f"📝 Criando {len(quesitos_list)} quesitos específicos")
    
    quesitos = []
    for i, quesito_dict in enumerate(quesitos_list):
        logger.debug(f"🔍 Processando quesito {i+1}: {quesito_dict.get('quesito_variavel', 'N/A')}")
        
        quesito = QuesitoPergunta(
            quesito_variavel=quesito_dict.get("quesito_variavel", ""),
            criterios=criar_quesito_criterio_from_dict(quesito_dict.get("criterios", {}))
        )
        quesitos.append(quesito)
    
    logger.info(f"✅ {len(quesitos)} quesitos específicos criados com sucesso")
    return quesitos

def obter_quesitos_para_tipo(tipo_questao: TipoQuestao, 
                           tipo_peca: TipoPeca = None) -> Tuple[QuesitosFixos, List[QuesitoPergunta]]:
    """
    Retorna os quesitos fixos e específicos para um tipo de questão.
    
    VERSÃO MODULAR: Carrega quesitos dos arquivos YAML da estrutura modular.
    
    Args:
        tipo_questao: Tipo da questão (PADRAO, PARECER, PECA)
        tipo_peca: Tipo específico de peça (se aplicável)
        
    Returns:
        Tuple com (quesitos_fixos, quesitos_especificos)
    """
    logger.info(f"🔄 Obtendo quesitos para tipo: {tipo_questao.value}")
    if tipo_peca:
        logger.info(f"📄 Tipo de peça: {tipo_peca.value}")
    
    # Obter quesitos usando o prompt_selector
    quesitos_fixos_dict, quesitos_especificos_list = prompt_selector.obter_quesitos_fixos(
        tipo_questao, tipo_peca
    )
    
    logger.info(f"📋 Quesitos fixos carregados: {list(quesitos_fixos_dict.keys())}")
    logger.info(f"📋 Quesitos específicos carregados: {len(quesitos_especificos_list)}")
    
    # Converter para modelos Pydantic
    quesitos_fixos = criar_quesitos_fixos_from_dict(quesitos_fixos_dict)
    quesitos_especificos = criar_quesitos_especificos_from_list(quesitos_especificos_list)
    
    logger.info("✅ Quesitos convertidos para modelos Pydantic com sucesso")
    return quesitos_fixos, quesitos_especificos

def criar_quesitos_fixos_padrao() -> QuesitosFixos:
    """
    Cria os quesitos fixos padrão aplicados a todas as questões.
    
    VERSÃO MODULAR: Carrega do arquivo YAML.
    """
    logger.info("🔄 Criando quesitos fixos padrão")
    quesitos_dict, _ = prompt_selector.obter_quesitos_fixos(TipoQuestao.PADRAO)
    quesitos = criar_quesitos_fixos_from_dict(quesitos_dict)
    logger.info("✅ Quesitos fixos padrão criados com sucesso")
    return quesitos

def criar_quesitos_especificos_parecer() -> List[QuesitoPergunta]:
    """
    Cria os quesitos específicos para questões tipo PARECER.
    
    VERSÃO MODULAR: Carrega do arquivo YAML.
    """
    logger.info("🔄 Criando quesitos específicos para PARECER")
    _, quesitos_list = prompt_selector.obter_quesitos_fixos(TipoQuestao.PARECER)
    quesitos = criar_quesitos_especificos_from_list(quesitos_list)
    logger.info("✅ Quesitos específicos para PARECER criados com sucesso")
    return quesitos

def criar_quesitos_especificos_peca(tipo_peca: TipoPeca = None) -> List[QuesitoPergunta]:
    """
    Cria quesitos específicos para questões tipo PEÇA PROCESSUAL.
    
    VERSÃO MODULAR: Carrega do arquivo YAML com especialização por tipo de peça.
    
    Args:
        tipo_peca: Tipo específico de peça (contestacao, apelacao, etc.)
    """
    logger.info(f"🔄 Criando quesitos específicos para PEÇA: {tipo_peca.value if tipo_peca else 'base'}")
    _, quesitos_list = prompt_selector.obter_quesitos_fixos(TipoQuestao.PECA, tipo_peca)
    quesitos = criar_quesitos_especificos_from_list(quesitos_list)
    logger.info("✅ Quesitos específicos para PEÇA criados com sucesso")
    return quesitos

def criar_quesitos_especificos_padrao() -> List[QuesitoPergunta]:
    """
    Cria quesitos específicos para questões tipo PADRÃO.
    
    VERSÃO MODULAR: Carrega do arquivo YAML.
    """
    logger.info("🔄 Criando quesitos específicos padrão")
    _, quesitos_list = prompt_selector.obter_quesitos_fixos(TipoQuestao.PADRAO)
    quesitos = criar_quesitos_especificos_from_list(quesitos_list)
    logger.info("✅ Quesitos específicos padrão criados com sucesso")
    return quesitos

def validar_quesitos_tipo(tipo_questao: TipoQuestao, tipo_peca: TipoPeca = None) -> bool:
    """
    Valida se existem quesitos configurados para o tipo especificado.
    
    Args:
        tipo_questao: Tipo da questão
        tipo_peca: Tipo específico de peça (se aplicável)
        
    Returns:
        True se quesitos válidos, False caso contrário
    """
    logger.info(f"🔍 Validando quesitos para tipo: {tipo_questao.value}")
    if tipo_peca:
        logger.info(f"📄 Tipo de peça: {tipo_peca.value}")
    
    try:
        quesitos_fixos, quesitos_especificos = obter_quesitos_para_tipo(tipo_questao, tipo_peca)
        
        # Verificar se pelo menos os quesitos fixos estão presentes
        valido = (
            quesitos_fixos is not None and
            hasattr(quesitos_fixos, 'argumentacao') and
            quesitos_fixos.argumentacao is not None
        )
        
        if valido:
            logger.info("✅ Quesitos validados com sucesso")
        else:
            logger.error("❌ Quesitos inválidos: estrutura incompleta")
        
        return valido
    except Exception as e:
        logger.error(f"❌ Erro ao validar quesitos: {e}")
        return False

def listar_tipos_peca_com_quesitos() -> List[str]:
    """
    Lista os tipos de peça que têm quesitos específicos configurados.
    
    Returns:
        Lista com os tipos de peça disponíveis
    """
    logger.info("🔍 Listando tipos de peça com quesitos configurados")
    tipos = prompt_selector.listar_tipos_peca_disponiveis()
    logger.info(f"✅ {len(tipos)} tipos de peça encontrados: {tipos}")
    return tipos

# ===================================================================================================== #
#                                  FUNÇÕES DE COMPATIBILIDADE                                          #
# ===================================================================================================== #

# Manter funções originais para compatibilidade durante a transição
# Estas podem ser removidas após confirmar que tudo funciona

def _criar_quesitos_fixos_legado() -> QuesitosFixos:
    """Função de compatibilidade - usar criar_quesitos_fixos_padrao()"""
    return criar_quesitos_fixos_padrao()

def _criar_quesitos_especificos_parecer_legado() -> List[QuesitoPergunta]:
    """Função de compatibilidade - usar criar_quesitos_especificos_parecer()"""
    return criar_quesitos_especificos_parecer()

def _criar_quesitos_especificos_peca_legado() -> List[QuesitoPergunta]:
    """Função de compatibilidade - usar criar_quesitos_especificos_peca()"""
    return criar_quesitos_especificos_peca()

def _criar_quesitos_especificos_padrao_legado() -> List[QuesitoPergunta]:
    """Função de compatibilidade - usar criar_quesitos_especificos_padrao()"""
    return criar_quesitos_especificos_padrao() 