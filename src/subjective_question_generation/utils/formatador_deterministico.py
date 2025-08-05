"""
Formatador determinístico para questões jurídicas.

Módulo simplificado que formata todas as informações coletadas no fluxo
em uma estrutura JSON final de QuestaoJuridica.
"""

import time
import uuid
from typing import Dict, Any, List, Optional
from loguru import logger

from ..models.schemas import (
    QuestaoJuridica, TipoQuestao, TipoPeca, QuesitoCriterio, 
    QuesitosFixos, QuesitoPergunta, QuestionCrewOutput, AnswerCrewOutput
)


def formatar_questao_juridica_deterministicamente(
    disciplina: str,
    tipo_questao: TipoQuestao,
    question_output: QuestionCrewOutput,
    answer_output: AnswerCrewOutput,
    quesitos_variaveis: List[dict],
    tempo_geracao: float,
    tipo_peca: Optional[TipoPeca] = None,
    quesitos_fixos_config: Optional[Dict[str, Any]] = None
) -> QuestaoJuridica:
    """
    Formata uma questão jurídica de forma determinística com todos os dados coletados.
    
    Args:
        disciplina: Nome da disciplina jurídica
        tipo_questao: Tipo da questão (PADRAO, PARECER, PECA)
        question_output: Dados da geração de conteúdo (texto, perguntas)
        answer_output: Dados da geração de resposta
        quesitos_variaveis: Lista de quesitos variáveis gerados
        tempo_geracao: Tempo total de geração em segundos
        tipo_peca: Tipo específico de peça (se aplicável)
        quesitos_fixos_config: Configuração de quesitos fixos do YAML
        
    Returns:
        QuestaoJuridica: Objeto formatado com todos os dados
    """
    logger.info("🔧 FORMATADOR: Iniciando formatação determinística")
    
    try:
        # 1. Gerar ID determinístico
        id_questao = _gerar_id_deterministico(disciplina, tipo_questao, question_output.texto_apoio)
        
        # 2. Criar quesitos fixos a partir da configuração YAML
        quesitos_fixos = _criar_quesitos_fixos_do_yaml(quesitos_fixos_config or {})
        
        # 3. Converter quesitos variáveis para modelo Pydantic
        quesitos_especificos = _converter_quesitos_variaveis(quesitos_variaveis)
        
        # 4. Extrair tópicos de avaliação dos quesitos
        topicos_avaliacao = _extrair_topicos_avaliacao(quesitos_especificos)
        
        # 5. Montar questão final
        questao = QuestaoJuridica(
            id_questao=id_questao,
            disciplina=disciplina,
            tipo_questao=tipo_questao,
            tipo_peca=tipo_peca,
            texto_apoio=question_output.texto_apoio,
            tipo_texto_apoio=question_output.tipo_texto_apoio,
            perguntas=question_output.perguntas,
            padrao_resposta=answer_output.padrao_resposta,
            topicos_avaliacao=topicos_avaliacao,
            quesitos_fixos=quesitos_fixos,
            quesitos_especificos=quesitos_especificos,
            tempo_geracao_segundos=tempo_geracao,
            timestamp_criacao=int(time.time())
        )
        
        logger.info("✅ FORMATADOR: Questão jurídica formatada com sucesso")
        logger.info(f"  🆔 ID: {id_questao}")
        logger.info(f"  📊 Quesitos fixos: {len(quesitos_fixos.__dict__)} itens")
        logger.info(f"  📋 Quesitos específicos: {len(quesitos_especificos)}")
        logger.info(f"  📝 Tópicos avaliação: {len(topicos_avaliacao)}")
        
        return questao
        
    except Exception as e:
        logger.error(f"❌ FORMATADOR: Erro na formatação: {e}")
        raise


def _gerar_id_deterministico(disciplina: str, tipo_questao: TipoQuestao, texto_apoio: str) -> str:
    """
    Gera um ID determinístico baseado no conteúdo da questão.
    
    Args:
        disciplina: Nome da disciplina
        tipo_questao: Tipo da questão
        texto_apoio: Texto de apoio da questão
        
    Returns:
        ID único e determinístico
    """
    # Usar hash do conteúdo para ID determinístico
    import hashlib
    
    content = f"{disciplina}_{tipo_questao.value}_{texto_apoio[:100]}"
    hash_content = hashlib.md5(content.encode()).hexdigest()[:12]
    
    timestamp = int(time.time())
    id_questao = f"questao_{tipo_questao.value}_{hash_content}_{timestamp}"
    
    logger.debug(f"🆔 ID gerado: {id_questao}")
    return id_questao


def _criar_quesitos_fixos_do_yaml(quesitos_fixos_config: Dict[str, Any]) -> QuesitosFixos:
    """
    Cria QuesitosFixos a partir dos dados do YAML.
    
    Args:
        quesitos_fixos_config: Dados carregados do quesitos_fixos.yaml
        
    Returns:
        QuesitosFixos: Modelo com os quesitos fixos reais do YAML
    """
    quesitos_data = quesitos_fixos_config.get("quesitos_fixos", {})
    
    if not quesitos_data:
        logger.warning("⚠️ Quesitos fixos não encontrados no YAML, usando valores padrão")
        # Fallback com valores padrão básicos
        return QuesitosFixos(
            argumentacao=QuesitoCriterio(),
            raciocinio=QuesitoCriterio(),
            comunicacao=QuesitoCriterio(),
            vernaculo=QuesitoCriterio(),
            linguagem_juridica=QuesitoCriterio()
        )
    
    logger.info(f"✅ Criando QuesitosFixos com {len(quesitos_data)} quesitos do YAML")
    
    # Função auxiliar para criar critério ou usar padrão
    def criar_criterio_ou_padrao(nome_quesito: str) -> QuesitoCriterio:
        criterios_dict = quesitos_data.get(nome_quesito, {})
        return QuesitoCriterio(
            conceito_0=criterios_dict.get("conceito_0", ""),
            conceito_1=criterios_dict.get("conceito_1", ""),
            conceito_2=criterios_dict.get("conceito_2", ""),
            conceito_3=criterios_dict.get("conceito_3", ""),
            conceito_4=criterios_dict.get("conceito_4", "")
        )
    
    # Criar modelo QuesitosFixos com dados reais do YAML
    quesitos_fixos = QuesitosFixos(
        argumentacao=criar_criterio_ou_padrao("argumentacao"),
        raciocinio=criar_criterio_ou_padrao("raciocinio"),
        comunicacao=criar_criterio_ou_padrao("comunicacao"),
        vernaculo=criar_criterio_ou_padrao("vernaculo"),
        linguagem_juridica=criar_criterio_ou_padrao("linguagem_juridica")
    )
    
    logger.info("✅ QuesitosFixos criados com dados reais do YAML")
    return quesitos_fixos


def _converter_quesitos_variaveis(quesitos_variaveis: List[dict]) -> List[QuesitoPergunta]:
    """
    Converte lista de dicionários de quesitos variáveis para objetos QuesitoPergunta.
    
    Args:
        quesitos_variaveis: Lista de dicionários com quesitos variáveis
        
    Returns:
        Lista de objetos QuesitoPergunta
    """
    quesitos_convertidos = []
    
    for i, quesito_dict in enumerate(quesitos_variaveis):
        try:
            # Extrair nome do quesito (compatível com ambos os formatos)
            nome = quesito_dict.get("nome") or quesito_dict.get("quesito_variavel", f"Quesito {i+1}")
            
            # Verificar se já está no formato correto com nome e conceito_X
            if all(f"conceito_{j}" in quesito_dict for j in range(5)):
                # Formato correto - usar diretamente
                quesito = QuesitoPergunta(
                    nome=nome,
                    conceito_0=quesito_dict["conceito_0"],
                    conceito_1=quesito_dict["conceito_1"],
                    conceito_2=quesito_dict["conceito_2"],
                    conceito_3=quesito_dict["conceito_3"],
                    conceito_4=quesito_dict["conceito_4"]
                )
            else:
                # Formato antigo ou incompleto - usar fallback
                quesito = QuesitoPergunta(
                    nome=nome,
                    conceito_0=quesito_dict.get("conceito_0", f"Inadequado: {nome}"),
                    conceito_1=quesito_dict.get("conceito_1", f"Limitado: {nome}"),
                    conceito_2=quesito_dict.get("conceito_2", f"Adequado: {nome}"),
                    conceito_3=quesito_dict.get("conceito_3", f"Bom: {nome}"),
                    conceito_4=quesito_dict.get("conceito_4", f"Excelente: {nome}")
                )
            
            quesitos_convertidos.append(quesito)
            logger.debug(f"✅ Quesito {i+1} convertido: {nome}")
            
        except Exception as e:
            logger.error(f"❌ Erro ao converter quesito {i+1}: {e}")
            # Criar quesito básico como fallback
            nome_fallback = f"Quesito Variável {i+1}"
            quesito_fallback = QuesitoPergunta(
                nome=nome_fallback,
                conceito_0=f"Inadequado: {nome_fallback}",
                conceito_1=f"Limitado: {nome_fallback}",
                conceito_2=f"Adequado: {nome_fallback}",
                conceito_3=f"Bom: {nome_fallback}",
                conceito_4=f"Excelente: {nome_fallback}"
            )
            quesitos_convertidos.append(quesito_fallback)
            logger.debug(f"✅ Quesito {i+1} criado como fallback: {nome_fallback}")
    
    logger.info(f"✅ {len(quesitos_convertidos)} quesitos variáveis convertidos")
    return quesitos_convertidos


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


# Função auxiliar para compatibilidade
def formatar_questao_simples(
    disciplina: str,
    tipo_questao: TipoQuestao,
    texto_apoio: str,
    perguntas: List[str],
    padrao_resposta: str,
    quesitos_variaveis: List[dict],
    tipo_peca: Optional[TipoPeca] = None
) -> QuestaoJuridica:
    """
    Versão simplificada do formatador para uso direto.
    
    Args:
        disciplina: Nome da disciplina
        tipo_questao: Tipo da questão
        texto_apoio: Texto de apoio
        perguntas: Lista de perguntas
        padrao_resposta: Padrão de resposta
        quesitos_variaveis: Quesitos variáveis
        tipo_peca: Tipo de peça (opcional)
        
    Returns:
        QuestaoJuridica formatada
    """
    # Criar outputs compatíveis
    question_output = QuestionCrewOutput(
        disciplina=disciplina,
        texto_apoio=texto_apoio,
        tipo_texto_apoio="caso_juridico",
        perguntas=perguntas
    )
    
    answer_output = AnswerCrewOutput(
        padrao_resposta=padrao_resposta
    )
    
    # Usar formatador principal
    return formatar_questao_juridica_deterministicamente(
        disciplina=disciplina,
        tipo_questao=tipo_questao,
        question_output=question_output,
        answer_output=answer_output,
        quesitos_variaveis=quesitos_variaveis,
        tempo_geracao=0.0,
        tipo_peca=tipo_peca
    )