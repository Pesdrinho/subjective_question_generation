"""
Quesitos determinísticos para avaliação de questões jurídicas.

Este módulo centraliza todos os quesitos de avaliação de forma determinística,
eliminando alucinações e garantindo consistência nas avaliações.
"""

from typing import Dict, List
from .models.base import QuesitoCriterio, QuesitosFixos, QuesitoPergunta, TipoQuestao

# ===================================================================================================== #
#                                    QUESITOS FIXOS DETERMINÍSTICOS                                    #
# ===================================================================================================== #

def criar_quesitos_fixos_padrao() -> QuesitosFixos:
    """
    Cria os quesitos fixos padrão aplicados a todas as questões.
    
    Estes quesitos são SEMPRE os mesmos, independente do tipo de questão,
    garantindo consistência na avaliação.
    """
    return QuesitosFixos(
        argumentacao=QuesitoCriterio(
            conceito_0="Ausência total de argumentação ou argumentação incoerente",
            conceito_1="Argumentação precária com falhas lógicas significativas", 
            conceito_2="Argumentação razoável com lógica, mas com algumas lacunas",
            conceito_3="Argumentação consistente e bem estruturada",
            conceito_4="Argumentação impecável com profundidade analítica"
        ),
        raciocinio=QuesitoCriterio(
            conceito_0="Raciocínio inexistente ou desconexo com o tema",
            conceito_1="Raciocínio confuso ou parcialmente desvinculado",
            conceito_2="Raciocínio claro mas com dificuldade em ideias complexas",
            conceito_3="Raciocínio jurídico-lógico bem desenvolvido",
            conceito_4="Raciocínio brilhante com articulação perfeita"
        ),
        comunicacao=QuesitoCriterio(
            conceito_0="Comunicação incompreensível ou com graves erros",
            conceito_1="Comunicação deficiente que dificulta compreensão",
            conceito_2="Comunicação compreensível mas poderia ser mais clara",
            conceito_3="Comunicação clara e eficaz",
            conceito_4="Comunicação impecável com fluidez e precisão"
        ),
        vernaculo=QuesitoCriterio(
            conceito_0="Erros graves que comprometem a compreensão",
            conceito_1="Múltiplos erros que prejudicam a leitura",
            conceito_2="Alguns erros que não prejudicam significativamente",
            conceito_3="Uso correto com eventuais deslizes menores",
            conceito_4="Domínio exemplar da língua portuguesa"
        ),
        linguagem_juridica=QuesitoCriterio(
            conceito_0="Uso inadequado ou ausência de terminologia jurídica",
            conceito_1="Terminologia básica com imprecisões significativas",
            conceito_2="Uso adequado com algumas imprecisões pontuais",
            conceito_3="Terminologia precisa e adequada ao contexto",
            conceito_4="Domínio exemplar da linguagem jurídica técnica"
        )
    )

# ===================================================================================================== #
#                                  QUESITOS ESPECÍFICOS POR TIPO                                       #
# ===================================================================================================== #

def criar_quesitos_especificos_parecer() -> List[QuesitoPergunta]:
    """
    Cria os 6 quesitos formais obrigatórios para questões tipo PARECER.
    
    Baseado na estrutura formal de pareceres jurídicos para órgãos públicos.
    """
    return [
        QuesitoPergunta(
            quesito_variavel="Estrutura Formal do Parecer",
            criterios=QuesitoCriterio(
                conceito_0="Não apresenta estrutura de parecer",
                conceito_1="Estrutura com graves falhas organizacionais",
                conceito_2="Estrutura reconhecível mas com inconsistências",
                conceito_3="Estrutura formal completa e organizada",
                conceito_4="Estrutura impecável e fluida"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Análise Jurídica dos Questionamentos",
            criterios=QuesitoCriterio(
                conceito_0="Não aborda ou aborda de forma completamente equivocada os questionamentos apresentados",
                conceito_1="Abordagem superficial com compreensão inadequada dos questionamentos jurídicos",
                conceito_2="Análise razoável mas sem o aprofundamento necessário para todos os questionamentos",
                conceito_3="Análise detalhada e fundamentada de todos os questionamentos com boa base jurídica",
                conceito_4="Análise exemplar, exaustiva e tecnicamente precisa de todos os aspectos questionados"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Fundamentação Legal e Doutrinária",
            criterios=QuesitoCriterio(
                conceito_0="Ausência de fundamentação legal ou fundamentação completamente inadequada",
                conceito_1="Fundamentação precária com citações imprecisas ou inadequadas ao caso",
                conceito_2="Fundamentação razoável mas com algumas lacunas na base legal ou doutrinária",
                conceito_3="Fundamentação sólida com citações precisas de legislação, doutrina e jurisprudência",
                conceito_4="Fundamentação exemplar com ampla base normativa, doutrinária e jurisprudencial atualizada"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Cobertura dos Pontos Essenciais",
            criterios=QuesitoCriterio(
                conceito_0="Não aborda ou aborda de forma insuficiente os pontos essenciais do parecer",
                conceito_1="Cobertura mínima dos pontos principais com omissões significativas",
                conceito_2="Cobertura adequada mas com algumas omissões ou superficialidade em pontos importantes",
                conceito_3="Cobertura abrangente de todos os pontos essenciais com tratamento adequado",
                conceito_4="Cobertura exemplar e sistemática de todos os aspectos com profundidade e precisão"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Conclusão e Orientação ao Órgão Consultante",
            criterios=QuesitoCriterio(
                conceito_0="Conclusão ausente, incoerente ou que não orienta adequadamente o órgão",
                conceito_1="Conclusão básica mas sem clareza suficiente para orientar a decisão do órgão",
                conceito_2="Conclusão razoável mas que poderia ser mais precisa ou orientativa",
                conceito_3="Conclusão clara, objetiva e que orienta adequadamente o órgão consultante",
                conceito_4="Conclusão exemplar, didática e que oferece orientação completa e prática ao órgão"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Sugestão de Resposta Prática",
            criterios=QuesitoCriterio(
                conceito_0="Não apresenta sugestão de resposta ou apresenta de forma inadequada",
                conceito_1="Sugestão básica mas sem elementos suficientes para aplicação prática",
                conceito_2="Sugestão razoável mas que carece de alguns elementos práticos importantes",
                conceito_3="Sugestão completa e prática que pode ser utilizada diretamente pelo órgão",
                conceito_4="Sugestão exemplar, completa e didática que serve como modelo de resposta"
            )
        )
    ]

def criar_quesitos_especificos_peca() -> List[QuesitoPergunta]:
    """
    Cria quesitos específicos para questões tipo PEÇA PROCESSUAL.
    
    Focados em estratégia de defesa e competência processual.
    """
    return [
        QuesitoPergunta(
            quesito_variavel="Estratégia Processual Adequada",
            criterios=QuesitoCriterio(
                conceito_0="Estratégia inexistente ou inadequada",
                conceito_1="Estratégia básica com falhas",
                conceito_2="Estratégia razoável com inadequações",
                conceito_3="Estratégia bem definida e adequada",
                conceito_4="Estratégia exemplar e perfeita"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Técnica de Peticionamento",
            criterios=QuesitoCriterio(
                conceito_0="Não demonstra domínio da técnica de peticionamento ou aplica incorretamente",
                conceito_1="Técnica básica com falhas significativas na estruturação da peça processual",
                conceito_2="Técnica adequada mas com algumas falhas na organização ou apresentação",
                conceito_3="Boa técnica de peticionamento com estrutura adequada e clara",
                conceito_4="Técnica exemplar demonstrando total domínio da arte do peticionamento"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Cobertura dos Pontos de Defesa",
            criterios=QuesitoCriterio(
                conceito_0="Não aborda ou aborda inadequadamente os pontos essenciais de defesa",
                conceito_1="Cobertura mínima dos pontos de defesa com omissões significativas",
                conceito_2="Cobertura razoável mas com algumas omissões em pontos importantes de defesa",
                conceito_3="Cobertura abrangente de todos os pontos essenciais de defesa",
                conceito_4="Cobertura exemplar e estratégica de todos os aspectos defensivos possíveis"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Fundamentação Processual e Material",
            criterios=QuesitoCriterio(
                conceito_0="Fundamentação ausente ou completamente inadequada",
                conceito_1="Fundamentação precária com base legal insuficiente para a defesa",
                conceito_2="Fundamentação razoável mas com algumas lacunas processuais ou materiais",
                conceito_3="Fundamentação sólida com base legal e processual adequada",
                conceito_4="Fundamentação exemplar com ampla base normativa e processual"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Eficácia da Defesa Proposta",
            criterios=QuesitoCriterio(
                conceito_0="Defesa ineficaz ou que não atende aos objetivos processuais",
                conceito_1="Defesa básica com baixa probabilidade de êxito processual",
                conceito_2="Defesa razoável com chances moderadas de êxito",
                conceito_3="Defesa eficaz com boa fundamentação e chances reais de êxito",
                conceito_4="Defesa exemplar com alta probabilidade de êxito e estratégia sofisticada"
            )
        )
    ]

def criar_quesitos_especificos_padrao() -> List[QuesitoPergunta]:
    """
    Cria quesitos específicos para questões tipo PADRÃO.
    
    Focados em conhecimento técnico e capacidade didática.
    """
    return [
        QuesitoPergunta(
            quesito_variavel="Domínio do Conhecimento Técnico",
            criterios=QuesitoCriterio(
                conceito_0="Não demonstra conhecimento",
                conceito_1="Conhecimento básico com lacunas",
                conceito_2="Conhecimento razoável sem aprofundamento",
                conceito_3="Bom domínio técnico com conceitos precisos",
                conceito_4="Domínio exemplar e atualizado"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Aplicação Prática dos Conceitos",
            criterios=QuesitoCriterio(
                conceito_0="Não consegue aplicar conceitos teóricos à prática ou aplica incorretamente",
                conceito_1="Aplicação prática básica com dificuldades na conexão teoria-prática",
                conceito_2="Aplicação prática razoável mas com algumas inadequações pontuais",
                conceito_3="Boa aplicação prática demonstrando compreensão da conexão teoria-prática",
                conceito_4="Aplicação prática exemplar com perfeita articulação entre teoria e casos concretos"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Clareza Didática na Exposição",
            criterios=QuesitoCriterio(
                conceito_0="Exposição confusa que não permite compreensão adequada do conteúdo",
                conceito_1="Exposição básica mas com dificuldades de compreensão em pontos importantes",
                conceito_2="Exposição razoável mas que poderia ser mais clara ou organizada",
                conceito_3="Exposição clara e didática que facilita a compreensão do conteúdo",
                conceito_4="Exposição exemplar, didática e que torna complexo em simples"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Cobertura Temática da Disciplina",
            criterios=QuesitoCriterio(
                conceito_0="Não aborda ou aborda inadequadamente os tópicos essenciais da disciplina",
                conceito_1="Cobertura mínima dos tópicos com omissões significativas",
                conceito_2="Cobertura razoável mas com algumas lacunas em tópicos importantes",
                conceito_3="Cobertura abrangente dos tópicos essenciais da disciplina",
                conceito_4="Cobertura exemplar e sistemática de todos os aspectos relevantes da disciplina"
            )
        ),
        QuesitoPergunta(
            quesito_variavel="Atualização e Relevância Jurídica",
            criterios=QuesitoCriterio(
                conceito_0="Não demonstra conhecimento de atualizações ou utiliza informações desatualizadas",
                conceito_1="Conhecimento básico de atualizações com algumas imprecisões ou lacunas",
                conceito_2="Conhecimento razoável de atualizações mas sem aprofundamento adequado",
                conceito_3="Bom conhecimento de atualizações jurisprudenciais e legislativas",
                conceito_4="Conhecimento exemplar e atualizado incluindo mudanças e tendências recentes"
            )
        )
    ]

# ===================================================================================================== #
#                                    FUNÇÃO PRINCIPAL DE ACESSO                                        #
# ===================================================================================================== #

def obter_quesitos_para_tipo(tipo_questao: TipoQuestao) -> tuple[QuesitosFixos, List[QuesitoPergunta]]:
    """
    Retorna os quesitos fixos e específicos para um tipo de questão.
    
    Args:
        tipo_questao: Tipo da questão (PADRAO, PARECER, PECA)
        
    Returns:
        Tuple com (quesitos_fixos, quesitos_especificos)
    """
    quesitos_fixos = criar_quesitos_fixos_padrao()
    
    if tipo_questao == TipoQuestao.PARECER:
        quesitos_especificos = criar_quesitos_especificos_parecer()
    elif tipo_questao == TipoQuestao.PECA:
        quesitos_especificos = criar_quesitos_especificos_peca()
    else:  # PADRAO ou qualquer outro
        quesitos_especificos = criar_quesitos_especificos_padrao()
    
    return quesitos_fixos, quesitos_especificos 