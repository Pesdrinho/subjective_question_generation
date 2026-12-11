"""
Carregador de quesitos para questões jurídicas.
Extrai quesitos dos arquivos YAML e converte para modelos Pydantic.
"""

from typing import Any, Dict, List

from loguru import logger

from ..models.schemas import QuesitoPergunta, TipoPeca, TipoQuestao
from .prompt_selector import prompt_selector


def extrair_quesitos_fixos_do_yaml(tipo_questao: TipoQuestao, tipo_peca: TipoPeca = None) -> List[QuesitoPergunta]:
    """
    Extrai quesitos fixos do YAML e converte para lista de QuesitoPergunta.
    """
    quesitos_fixos_dict, _ = prompt_selector.obter_quesitos_fixos(tipo_questao, tipo_peca)
    
    quesitos_lista = []
    
    for nome_quesito, conceitos in quesitos_fixos_dict.items():
        quesito = QuesitoPergunta(
            # Nome de exibição vem do YAML; a chave em snake_case é só o fallback
            nome=conceitos.get('nome') or nome_quesito.replace('_', ' ').title(),
            nao_aplica=conceitos.get('nao_aplica'),  # Captura o campo nao_aplica se existir
            conceito_0=conceitos.get('conceito_0', ''),
            conceito_1=conceitos.get('conceito_1', ''),
            conceito_2=conceitos.get('conceito_2', ''),
            conceito_3=conceitos.get('conceito_3', ''),
            conceito_4=conceitos.get('conceito_4') or ''
        )
        quesitos_lista.append(quesito)
    
    logger.info(f"✅ {len(quesitos_lista)} quesitos fixos extraídos")
    return quesitos_lista


def converter_quesitos_especificos(quesitos_especificos: List[Dict[str, Any]]) -> List[QuesitoPergunta]:
    """
    Converte lista de quesitos específicos para QuesitoPergunta.
    """
    quesitos_lista = []
    
    for quesito_data in quesitos_especificos:
        if isinstance(quesito_data, dict):
            if "quesito_variavel" in quesito_data and "criterios" in quesito_data:
                # Nova estrutura
                criterios = quesito_data["criterios"]
                quesito = QuesitoPergunta(
                    nome=quesito_data["quesito_variavel"],
                    conceito_0=criterios.get("conceito_0", ""),
                    conceito_1=criterios.get("conceito_1", ""),
                    conceito_2=criterios.get("conceito_2", ""),
                    conceito_3=criterios.get("conceito_3", ""),
                    conceito_4=criterios.get("conceito_4", "")
                )
                quesitos_lista.append(quesito)
            elif "nome" in quesito_data:
                # Estrutura antiga - converter
                quesito = QuesitoPergunta(
                    nome=quesito_data.get("nome", ""),
                    conceito_0=quesito_data.get("conceito_0", ""),
                    conceito_1=quesito_data.get("conceito_1", ""),
                    conceito_2=quesito_data.get("conceito_2", ""),
                    conceito_3=quesito_data.get("conceito_3", ""),
                    conceito_4=quesito_data.get("conceito_4", "")
                )
                quesitos_lista.append(quesito)
    
    logger.info(f"✅ {len(quesitos_lista)} quesitos específicos convertidos")
    return quesitos_lista


def criar_quesitos_fallback(numero_quesitos: int = 8) -> List[QuesitoPergunta]:
    """
    Cria quesitos de fallback quando o parsing falha.
    """
    quesitos_padrao = [
        "Estratégia Processual",
        "Fundamentação Legal",
        "Técnica de Argumentação", 
        "Análise de Competência",
        "Formulação de Pedidos",
        "Aspectos Procedimentais",
        "Documentação Probatória",
        "Capacidade Persuasiva"
    ]
    
    quesitos_lista = []
    
    for i in range(numero_quesitos):
        nome = quesitos_padrao[i] if i < len(quesitos_padrao) else f"Quesito {i+1}"
        
        quesito = QuesitoPergunta(
            nome=nome,
            conceito_0="Demonstra falhas grotescas ou ausência total do conhecimento esperado",
            conceito_1="Apresenta conhecimento básico, mas com falhas significativas de estrutura",
            conceito_2="Demonstra conhecimento médio com algumas lacunas técnicas",
            conceito_3="Apresenta conhecimento sólido e domínio técnico adequado",
            conceito_4="Demonstra excelência técnica e conhecimento exemplar"
        )
        quesitos_lista.append(quesito)
    
    logger.info(f"✅ {numero_quesitos} quesitos de fallback criados")
    return quesitos_lista


def obter_quesitos_para_formatacao(quesitos_fixos_config: Dict[str, Any], 
                                 quesitos_variaveis: List[Dict[str, Any]],
                                 tipo_questao: TipoQuestao,
                                 tipo_peca: TipoPeca = None) -> tuple[List[QuesitoPergunta], List[QuesitoPergunta]]:
    """
    Obtém quesitos fixos e variáveis prontos para formatação.
    """
    # Extrair quesitos fixos
    quesitos_fixos = extrair_quesitos_fixos_do_yaml(tipo_questao, tipo_peca)
    
    # Converter quesitos variáveis
    quesitos_variaveis_convertidos = converter_quesitos_especificos(quesitos_variaveis)
    
    if not quesitos_variaveis_convertidos:
        logger.warning("⚠️ Nenhum quesito variável válido encontrado, usando fallback")
        quesitos_variaveis_convertidos = criar_quesitos_fallback()
    
    logger.info(f"✅ Formatação: {len(quesitos_fixos)} fixos + {len(quesitos_variaveis_convertidos)} variáveis")
    return quesitos_fixos, quesitos_variaveis_convertidos 