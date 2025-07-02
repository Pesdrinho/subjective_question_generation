"""
Carregador modular de quesitos para questões jurídicas.

Este módulo substitui o quesitos_constantes.py, carregando quesitos
de forma modular baseado nas configurações YAML por tipo de questão.
"""

from typing import List, Tuple
try:
    from ..models.base import QuesitoCriterio, QuesitosFixos, QuesitoPergunta, TipoQuestao, TipoPeca
except ImportError:
    from models.base import QuesitoCriterio, QuesitosFixos, QuesitoPergunta, TipoQuestao, TipoPeca
from .prompt_selector import prompt_selector

def criar_quesito_criterio_from_dict(criterios_dict: dict) -> QuesitoCriterio:
    """
    Cria um QuesitoCriterio a partir de um dicionário.
    
    Args:
        criterios_dict: Dicionário com os conceitos (conceito_0, conceito_1, etc.)
        
    Returns:
        QuesitoCriterio configurado
    """
    return QuesitoCriterio(
        conceito_0=criterios_dict.get("conceito_0", ""),
        conceito_1=criterios_dict.get("conceito_1", ""),
        conceito_2=criterios_dict.get("conceito_2", ""),
        conceito_3=criterios_dict.get("conceito_3"),
        conceito_4=criterios_dict.get("conceito_4")
    )

def criar_quesitos_fixos_from_dict(quesitos_dict: dict) -> QuesitosFixos:
    """
    Cria QuesitosFixos a partir de um dicionário.
    
    Args:
        quesitos_dict: Dicionário com os quesitos fixos
        
    Returns:
        QuesitosFixos configurado
    """
    return QuesitosFixos(
        argumentacao=criar_quesito_criterio_from_dict(quesitos_dict.get("argumentacao", {})),
        raciocinio=criar_quesito_criterio_from_dict(quesitos_dict.get("raciocinio", {})),
        comunicacao=criar_quesito_criterio_from_dict(quesitos_dict.get("comunicacao", {})),
        vernaculo=criar_quesito_criterio_from_dict(quesitos_dict.get("vernaculo", {})),
        linguagem_juridica=criar_quesito_criterio_from_dict(quesitos_dict.get("linguagem_juridica", {}))
    )

def criar_quesitos_especificos_from_list(quesitos_list: list) -> List[QuesitoPergunta]:
    """
    Cria lista de QuesitoPergunta a partir de uma lista de dicionários.
    
    Args:
        quesitos_list: Lista de dicionários com quesitos específicos
        
    Returns:
        Lista de QuesitoPergunta configurados
    """
    quesitos = []
    
    for quesito_dict in quesitos_list:
        quesito = QuesitoPergunta(
            quesito_variavel=quesito_dict.get("quesito_variavel", ""),
            criterios=criar_quesito_criterio_from_dict(quesito_dict.get("criterios", {}))
        )
        quesitos.append(quesito)
    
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
    # Obter quesitos usando o prompt_selector
    quesitos_fixos_dict, quesitos_especificos_list = prompt_selector.obter_quesitos_fixos(
        tipo_questao, tipo_peca
    )
    
    # Converter para modelos Pydantic
    quesitos_fixos = criar_quesitos_fixos_from_dict(quesitos_fixos_dict)
    quesitos_especificos = criar_quesitos_especificos_from_list(quesitos_especificos_list)
    
    return quesitos_fixos, quesitos_especificos

def criar_quesitos_fixos_padrao() -> QuesitosFixos:
    """
    Cria os quesitos fixos padrão aplicados a todas as questões.
    
    VERSÃO MODULAR: Carrega do arquivo YAML.
    """
    quesitos_dict, _ = prompt_selector.obter_quesitos_fixos(TipoQuestao.PADRAO)
    return criar_quesitos_fixos_from_dict(quesitos_dict)

def criar_quesitos_especificos_parecer() -> List[QuesitoPergunta]:
    """
    Cria os quesitos específicos para questões tipo PARECER.
    
    VERSÃO MODULAR: Carrega do arquivo YAML.
    """
    _, quesitos_list = prompt_selector.obter_quesitos_fixos(TipoQuestao.PARECER)
    return criar_quesitos_especificos_from_list(quesitos_list)

def criar_quesitos_especificos_peca(tipo_peca: TipoPeca = None) -> List[QuesitoPergunta]:
    """
    Cria quesitos específicos para questões tipo PEÇA PROCESSUAL.
    
    VERSÃO MODULAR: Carrega do arquivo YAML com especialização por tipo de peça.
    
    Args:
        tipo_peca: Tipo específico de peça (contestacao, apelacao, etc.)
    """
    _, quesitos_list = prompt_selector.obter_quesitos_fixos(TipoQuestao.PECA, tipo_peca)
    return criar_quesitos_especificos_from_list(quesitos_list)

def criar_quesitos_especificos_padrao() -> List[QuesitoPergunta]:
    """
    Cria quesitos específicos para questões tipo PADRÃO.
    
    VERSÃO MODULAR: Carrega do arquivo YAML.
    """
    _, quesitos_list = prompt_selector.obter_quesitos_fixos(TipoQuestao.PADRAO)
    return criar_quesitos_especificos_from_list(quesitos_list)

def validar_quesitos_tipo(tipo_questao: TipoQuestao, tipo_peca: TipoPeca = None) -> bool:
    """
    Valida se existem quesitos configurados para o tipo especificado.
    
    Args:
        tipo_questao: Tipo da questão
        tipo_peca: Tipo específico de peça (se aplicável)
        
    Returns:
        True se quesitos válidos, False caso contrário
    """
    try:
        quesitos_fixos, quesitos_especificos = obter_quesitos_para_tipo(tipo_questao, tipo_peca)
        
        # Verificar se pelo menos os quesitos fixos estão presentes
        return (
            quesitos_fixos is not None and
            hasattr(quesitos_fixos, 'argumentacao') and
            quesitos_fixos.argumentacao is not None
        )
    except Exception:
        return False

def listar_tipos_peca_com_quesitos() -> List[str]:
    """
    Lista os tipos de peça que têm quesitos específicos configurados.
    
    Returns:
        Lista com os tipos de peça disponíveis
    """
    return prompt_selector.listar_tipos_peca_disponiveis()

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