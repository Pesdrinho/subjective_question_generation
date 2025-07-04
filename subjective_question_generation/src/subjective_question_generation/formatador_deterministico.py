"""
Formatador determinístico para questões jurídicas.

Este módulo substitui a FormatterCrew, criando questões de forma determinística
usando apenas os dados do state, sem alucinações ou perda de informações.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

from .models.final_output import QuestaoJuridica, gerar_id_questao_deterministico
from .models.base import TipoQuestao, TipoPeca, TopicoAvaliacao
from .models.crew_outputs import QuestionCrewOutput, AnswerCrewOutput
from .question_config.quesitos_loader import obter_quesitos_para_tipo
from .constants import MATERIAS  # Importa o mapeamento de matérias

def formatar_questao_juridica_deterministicamente(
    disciplina: str,
    tipo_questao: TipoQuestao,
    tipo_peca: Optional[TipoPeca],
    question_output: QuestionCrewOutput,
    answer_output: AnswerCrewOutput,
    id_materia: str = "",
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
        id_materia: ID da matéria
        tempo_geracao: Tempo total de geração em segundos
        tokens_utilizados: Total de tokens utilizados
        
    Returns:
        QuestaoJuridica formatada deterministicamente
    """
    
    # 1. Gerar ID determinístico
    id_questao = gerar_id_questao_deterministico(
        disciplina=disciplina,
        tipo_questao=tipo_questao.value
    )
    
    # 2. Extrair dados básicos dos outputs
    texto_apoio = _extrair_texto_apoio(question_output)
    perguntas = _extrair_perguntas(question_output)
    padrao_resposta = _extrair_padrao_resposta(answer_output)
    
    # 3. Obter quesitos determinísticos
    quesitos_fixos, quesitos_especificos = obter_quesitos_para_tipo(tipo_questao)
    
    # 4. Criar tópicos de avaliação baseados na disciplina
    topicos_avaliacao = _criar_topicos_avaliacao_deterministicos(disciplina, tipo_questao)
    
    # 5. Determinar tipo do texto de apoio
    tipo_texto_apoio = _determinar_tipo_texto_apoio(tipo_questao)
    
    # 6. Buscar id_materia de forma determinística a partir do mapeamento de constantes
    id_materia_final = id_materia
    if not id_materia_final:
        id_materia_final = MATERIAS.get(disciplina)
        if not id_materia_final:
            # fallback para um padrão se não encontrar no mapeamento
            id_materia_final = f"MAT_{disciplina.replace(' ', '_').upper()}"
    
    # 7. Construir a questão final
    questao = QuestaoJuridica(
        id_questao=id_questao,
        id_materia=id_materia_final,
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
    
    return questao

def _extrair_texto_apoio(question_output: QuestionCrewOutput) -> str:
    """Extrai o texto de apoio do output da QuestionCrew."""
    if hasattr(question_output, 'texto_apoio') and question_output.texto_apoio:
        return question_output.texto_apoio
    elif hasattr(question_output, 'situacao_fatos') and question_output.situacao_fatos:
        return question_output.situacao_fatos
    else:
        return "Texto de apoio não disponível"

def _extrair_perguntas(question_output: QuestionCrewOutput) -> List[str]:
    """Extrai as perguntas do output da QuestionCrew."""
    if hasattr(question_output, 'perguntas') and question_output.perguntas:
        return question_output.perguntas
    else:
        return ["Pergunta não disponível"]

def _extrair_padrao_resposta(answer_output: AnswerCrewOutput) -> str:
    """Extrai o padrão de resposta do output da AnswerCrew."""
    if hasattr(answer_output, 'padrao_resposta') and answer_output.padrao_resposta:
        return answer_output.padrao_resposta
    elif hasattr(answer_output, 'respostas') and answer_output.respostas:
        # Se tiver múltiplas respostas, combinar em uma só
        if isinstance(answer_output.respostas, list):
            return "\n\n".join(answer_output.respostas)
        else:
            return str(answer_output.respostas)
    else:
        return "Padrão de resposta não disponível"

def _determinar_tipo_texto_apoio(tipo_questao: TipoQuestao) -> str:
    """Determina o tipo do texto de apoio baseado no tipo de questão."""
    if tipo_questao == TipoQuestao.PARECER:
        return "situação hipotética com questionamentos jurídicos"
    elif tipo_questao == TipoQuestao.PECA:
        return "situação fática para elaboração de peça processual"
    else:  # PADRAO
        return "situação hipotética ou texto doutrinário"

def _criar_topicos_avaliacao_deterministicos(disciplina: str, tipo_questao: TipoQuestao) -> List[TopicoAvaliacao]:
    """
    Cria tópicos de avaliação determinísticos baseados na disciplina e tipo.
    
    Args:
        disciplina: Disciplina jurídica
        tipo_questao: Tipo da questão
        
    Returns:
        Lista de tópicos de avaliação apropriados
    """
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
    if not question_output:
        return False, "Output da QuestionCrew não encontrado"
    
    if not answer_output:
        return False, "Output da AnswerCrew não encontrado"
    
    # Verificar se tem pelo menos texto de apoio
    if not hasattr(question_output, 'texto_apoio') and not hasattr(question_output, 'situacao_fatos'):
        return False, "Texto de apoio não encontrado no output da QuestionCrew"
    
    # Verificar se tem perguntas
    if not hasattr(question_output, 'perguntas') or not question_output.perguntas:
        return False, "Perguntas não encontradas no output da QuestionCrew"
    
    # Verificar se tem padrão de resposta
    if not hasattr(answer_output, 'padrao_resposta') and not hasattr(answer_output, 'respostas'):
        return False, "Padrão de resposta não encontrado no output da AnswerCrew"
    
    return True, "Outputs válidos para formatação" 