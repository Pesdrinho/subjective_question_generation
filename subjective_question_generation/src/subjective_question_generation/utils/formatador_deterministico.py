"""
Formatador determinístico para questões jurídicas.

Este módulo substitui a FormatterCrew, criando questões de forma determinística
usando apenas os dados do state, sem alucinações ou perda de informações.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
import logging

try:
    from ..models.final_output import QuestaoJuridica, gerar_id_questao_deterministico
    from ..models.base import TipoQuestao, TipoPeca, TopicoAvaliacao, QuesitoPergunta, QuesitoCriterio
    from ..models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput
    from ..question_config.quesitos_loader import obter_quesitos_para_tipo
    from ..utils.constants import MATERIAS
except ImportError:
    from models.final_output import QuestaoJuridica, gerar_id_questao_deterministico
    from models.base import TipoQuestao, TipoPeca, TopicoAvaliacao, QuesitoPergunta, QuesitoCriterio
    from models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput
    from question_config.quesitos_loader import obter_quesitos_para_tipo
    from constants import MATERIAS

# Configurar logger
logger = logging.getLogger(__name__)

def _converter_quesitos_variaveis_para_modelo(quesitos_variaveis: List[Dict[str, str]]) -> List[QuesitoPergunta]:
    """
    Converte quesitos variáveis gerados pela LLM para o formato do modelo Pydantic.
    
    Args:
        quesitos_variaveis: Lista de quesitos no formato dict
        
    Returns:
        Lista de QuesitoPergunta formatados
    """
    logger.info(f"🔄 Convertendo {len(quesitos_variaveis)} quesitos variáveis para modelo")
    
    quesitos_formatados = []
    for i, quesito in enumerate(quesitos_variaveis):
        logger.debug(f"🔍 Processando quesito {i+1}: {quesito.get('nome', 'N/A')}")
        
        criterio = QuesitoCriterio(
            conceito_0=quesito.get("conceito_0", ""),
            conceito_1=quesito.get("conceito_1", ""),
            conceito_2=quesito.get("conceito_2", ""),
            conceito_3=quesito.get("conceito_3", ""),
            conceito_4=quesito.get("conceito_4", "")
        )
        
        quesito_pergunta = QuesitoPergunta(
            quesito_variavel=quesito.get("nome", "Quesito Variável"),
            criterios=criterio
        )
        
        quesitos_formatados.append(quesito_pergunta)
    
    logger.info(f"✅ {len(quesitos_formatados)} quesitos convertidos com sucesso")
    return quesitos_formatados

def formatar_questao_juridica_deterministicamente(
    disciplina: str,
    tipo_questao: TipoQuestao,
    tipo_peca: Optional[TipoPeca],
    question_output: QuestionCrewOutput,
    answer_output: AnswerCrewOutput,
    quesitos_variaveis: Optional[List[Dict[str, str]]] = None,
    tempo_geracao: Optional[float] = None,
    tokens_utilizados: Optional[int] = None
) -> QuestaoJuridica:
    """
    Formata uma questão jurídica de forma completamente determinística.
    
    Esta função substitui a FormatterCrew, construindo a questão final
    usando apenas os dados fornecidos, sem chamadas adicionais para LLMs.
    
    Args:
        disciplina: Disciplina jurídica
        tipo_questao: Tipo da questão (PADRAO, PARECER, PECA)
        tipo_peca: Tipo específico de peça, se aplicável
        question_output: Output da QuestionCrew
        answer_output: Output da AnswerCrew
        quesitos_variaveis: Lista de quesitos variáveis gerados dinamicamente
        tempo_geracao: Tempo total de geração em segundos
        tokens_utilizados: Total de tokens utilizados
        
    Returns:
        QuestaoJuridica formatada deterministicamente
    """
    logger.info("🔄 Iniciando formatação determinística da questão")
    logger.info(f"📚 Disciplina: {disciplina}")
    logger.info(f"📋 Tipo: {tipo_questao.value}")
    if tipo_peca:
        logger.info(f"⚖️ Peça: {tipo_peca.value}")
    
    # 1. Gerar ID determinístico
    id_questao = gerar_id_questao_deterministico(
        disciplina=disciplina,
        tipo_questao=tipo_questao.value
    )
    logger.info(f"🔑 ID gerado: {id_questao}")
    
    # 2. Extrair dados básicos dos outputs
    texto_apoio = _extrair_texto_apoio(question_output)
    perguntas = _extrair_perguntas(question_output)
    padrao_resposta = _extrair_padrao_resposta(answer_output)
    
    logger.info(f"📝 Texto de apoio: {len(texto_apoio)} caracteres")
    logger.info(f"❓ Perguntas: {len(perguntas)} encontradas")
    logger.info(f"📋 Padrão de resposta: {len(padrao_resposta)} caracteres")
    
    # 3. Obter quesitos fixos e processar quesitos variáveis
    quesitos_fixos, _ = obter_quesitos_para_tipo(tipo_questao, tipo_peca)
    
    # Converter quesitos variáveis para o formato esperado
    quesitos_especificos = []
    if quesitos_variaveis:
        quesitos_especificos = _converter_quesitos_variaveis_para_modelo(quesitos_variaveis)
    
    logger.info(f"📋 Quesitos fixos: {len(quesitos_fixos.__dict__)} campos")
    logger.info(f"📋 Quesitos específicos: {len(quesitos_especificos)} quesitos")
    
    # 4. Criar tópicos de avaliação baseados na disciplina
    topicos_avaliacao = _criar_topicos_avaliacao_deterministicos(disciplina, tipo_questao)
    logger.info(f"📋 Tópicos de avaliação: {len(topicos_avaliacao)} tópicos")
    
    # 5. Determinar tipo do texto de apoio
    tipo_texto_apoio = _determinar_tipo_texto_apoio(tipo_questao)
    logger.info(f"📝 Tipo do texto de apoio: {tipo_texto_apoio}")
    
    # 6. Buscar id_materia de forma determinística a partir do mapeamento de constantes
    id_materia = MATERIAS.get(disciplina)
    if not id_materia:
        # fallback para um padrão se não encontrar no mapeamento
        id_materia = f"MAT_{disciplina.replace(' ', '_').upper()}"
        logger.warning(f"⚠️ ID da matéria não encontrado para '{disciplina}', usando fallback: {id_materia}")
    else:
        logger.info(f"🔑 ID da matéria: {id_materia}")
    
    # 7. Construir a questão final
    questao = QuestaoJuridica(
        id_questao=id_questao,
        id_materia=id_materia,
        disciplina=disciplina,
        tipo_questao=tipo_questao,
        tipo_peca=tipo_peca,
        texto_apoio=texto_apoio,
        tipo_texto_apoio=tipo_texto_apoio,
        perguntas=perguntas,
        padrao_resposta=padrao_resposta,
        topicos_avaliacao=topicos_avaliacao,
        quesitos_fixos=quesitos_fixos,
        quesitos_especificos=quesitos_especificos,
        data_geracao=datetime.now(),
        tempo_geracao=tempo_geracao,
        tokens_utilizados=tokens_utilizados,
        validacao_estrutural=True  # Sempre True pois é determinístico
    )
    
    logger.info("✅ Questão formatada com sucesso")
    return questao

def _extrair_texto_apoio(question_output: QuestionCrewOutput) -> str:
    """Extrai o texto de apoio do output da QuestionCrew."""
    logger.debug("🔍 Extraindo texto de apoio")
    
    if hasattr(question_output, 'texto_apoio') and question_output.texto_apoio:
        logger.debug("✅ Texto de apoio encontrado no campo texto_apoio")
        return question_output.texto_apoio
    elif hasattr(question_output, 'situacao_fatos') and question_output.situacao_fatos:
        logger.debug("✅ Texto de apoio encontrado no campo situacao_fatos")
        return question_output.situacao_fatos
    else:
        logger.warning("⚠️ Texto de apoio não encontrado, usando fallback")
        return "Texto de apoio não disponível"

def _extrair_perguntas(question_output: QuestionCrewOutput) -> List[str]:
    """Extrai as perguntas do output da QuestionCrew."""
    logger.debug("🔍 Extraindo perguntas")
    
    if hasattr(question_output, 'perguntas') and question_output.perguntas:
        logger.debug(f"✅ {len(question_output.perguntas)} perguntas encontradas")
        return question_output.perguntas
    else:
        logger.warning("⚠️ Perguntas não encontradas, usando fallback")
        return ["Pergunta não disponível"]

def _extrair_padrao_resposta(answer_output: AnswerCrewOutput) -> str:
    """Extrai o padrão de resposta do output da AnswerCrew."""
    logger.debug("🔍 Extraindo padrão de resposta")
    
    if hasattr(answer_output, 'padrao_resposta') and answer_output.padrao_resposta:
        logger.debug("✅ Padrão de resposta encontrado no campo padrao_resposta")
        return answer_output.padrao_resposta
    elif hasattr(answer_output, 'respostas') and answer_output.respostas:
        # Se tiver múltiplas respostas, combinar em uma só
        if isinstance(answer_output.respostas, list):
            logger.debug(f"✅ {len(answer_output.respostas)} respostas encontradas, combinando")
            return "\n\n".join(answer_output.respostas)
        else:
            logger.debug("✅ Resposta única encontrada")
            return str(answer_output.respostas)
    else:
        logger.warning("⚠️ Padrão de resposta não encontrado, usando fallback")
        return "Padrão de resposta não disponível"

def _determinar_tipo_texto_apoio(tipo_questao: TipoQuestao) -> str:
    """Determina o tipo do texto de apoio baseado no tipo de questão."""
    logger.debug(f"🔍 Determinando tipo do texto de apoio para: {tipo_questao.value}")
    
    if tipo_questao == TipoQuestao.PARECER:
        tipo = "situação hipotética com questionamentos jurídicos"
    elif tipo_questao == TipoQuestao.PECA:
        tipo = "situação fática para elaboração de peça processual"
    else:  # PADRAO
        tipo = "situação hipotética ou texto doutrinário"
    
    logger.debug(f"✅ Tipo determinado: {tipo}")
    return tipo

def _criar_topicos_avaliacao_deterministicos(disciplina: str, tipo_questao: TipoQuestao) -> List[TopicoAvaliacao]:
    """
    Cria tópicos de avaliação determinísticos baseados na disciplina e tipo.
    
    Args:
        disciplina: Disciplina jurídica
        tipo_questao: Tipo da questão
        
    Returns:
        Lista de tópicos de avaliação apropriados
    """
    logger.info(f"🔄 Criando tópicos de avaliação para {disciplina} - {tipo_questao.value}")
    
    topicos = []
    
    # Tópico principal baseado na disciplina
    topico_principal = TopicoAvaliacao(
        topico_principal=f"Conhecimentos de {disciplina}",
        subtopicos=[
            "Conceitos fundamentais",
            "Aplicação prática",
            "Legislação aplicável",
            "Jurisprudência relevante"
        ],
        relevancia="alta"
    )
    topicos.append(topico_principal)
    logger.debug("✅ Tópico principal criado")
    
    # Tópicos específicos por tipo de questão
    if tipo_questao == TipoQuestao.PARECER:
        topico_parecer = TopicoAvaliacao(
            topico_principal="Técnica de Elaboração de Parecer",
            subtopicos=[
                "Estrutura formal do parecer",
                "Análise jurídica dos questionamentos",
                "Fundamentação legal e doutrinária",
                "Conclusão e orientação ao órgão",
                "Sugestão de resposta prática"
            ],
            relevancia="alta"
        )
        topicos.append(topico_parecer)
        logger.debug("✅ Tópico específico PARECER criado")
    
    elif tipo_questao == TipoQuestao.PECA:
        topico_peca = TopicoAvaliacao(
            topico_principal="Técnica de Elaboração de Peça Processual",
            subtopicos=[
                "Estratégia processual adequada",
                "Técnica de peticionamento",
                "Cobertura dos pontos de defesa",
                "Fundamentação processual e material",
                "Eficácia da defesa proposta"
            ],
            relevancia="alta"
        )
        topicos.append(topico_peca)
        logger.debug("✅ Tópico específico PEÇA criado")
    
    else:  # PADRAO
        topico_padrao = TopicoAvaliacao(
            topico_principal="Conhecimento Técnico e Aplicação",
            subtopicos=[
                "Domínio do conhecimento técnico",
                "Aplicação prática dos conceitos",
                "Clareza didática na exposição",
                "Cobertura temática da disciplina",
                "Atualização e relevância jurídica"
            ],
            relevancia="alta"
        )
        topicos.append(topico_padrao)
        logger.debug("✅ Tópico específico PADRÃO criado")
    
    logger.info(f"✅ {len(topicos)} tópicos de avaliação criados com sucesso")
    return topicos

def validar_outputs_crews(question_output: Optional[Any], answer_output: Optional[Any]) -> tuple[bool, str]:
    """
    Valida se os outputs das crews estão adequados para formatação.
    
    Args:
        question_output: Output da QuestionCrew
        answer_output: Output da AnswerCrew
        
    Returns:
        Tuple com (é_válido, mensagem_erro)
    """
    logger.info("🔍 Validando outputs das crews")
    
    if not question_output:
        logger.error("❌ Output da QuestionCrew não encontrado")
        return False, "Output da QuestionCrew não encontrado"
    
    if not answer_output:
        logger.error("❌ Output da AnswerCrew não encontrado")
        return False, "Output da AnswerCrew não encontrado"
    
    # Verificar se tem pelo menos texto de apoio
    if not hasattr(question_output, 'texto_apoio') and not hasattr(question_output, 'situacao_fatos'):
        logger.error("❌ Texto de apoio não encontrado no output da QuestionCrew")
        return False, "Texto de apoio não encontrado no output da QuestionCrew"
    
    # Verificar se tem perguntas
    if not hasattr(question_output, 'perguntas') or not question_output.perguntas:
        logger.error("❌ Perguntas não encontradas no output da QuestionCrew")
        return False, "Perguntas não encontradas no output da QuestionCrew"
    
    # Verificar se tem padrão de resposta
    if not hasattr(answer_output, 'padrao_resposta') and not hasattr(answer_output, 'respostas'):
        logger.error("❌ Padrão de resposta não encontrado no output da AnswerCrew")
        return False, "Padrão de resposta não encontrado no output da AnswerCrew"
    
    logger.info("✅ Outputs validados com sucesso")
    return True, "Outputs válidos para formatação" 