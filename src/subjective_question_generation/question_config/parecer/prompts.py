"""
Configuração de prompts para questões PARECER.

Este módulo define os PromptTemplates do Langchain para geração
de questões jurídicas do tipo PARECER.
"""

from langchain_core.prompts import PromptTemplate

# Configurações
NUMERO_PERGUNTAS = 1
NUMERO_QUESITOS_VARIAVEIS = 8

# PromptTemplate para geração de texto de apoio
PROMPT_TEXTO_APOIO = PromptTemplate(
    input_variables=["disciplina"],
    template="""Você é um especialista em direito para concursos públicos e elaboração de pareceres jurídicos.

Sua tarefa é criar um TEXTO DE APOIO contextualizado para uma questão de PARECER JURÍDICO na disciplina: {disciplina}

**INSTRUÇÕES ESPECÍFICAS:**

1. Crie uma situação complexa que demande análise jurídica aprofundada
2. Apresente um caso com múltiplas questões jurídicas interligadas
3. Inclua elementos que exijam consulta doutrinária e jurisprudencial
4. Use linguagem técnica apropriada para pareceres
5. O texto deve ter entre 200-400 palavras
6. Apresente dilemas jurídicos que demandem posicionamento fundamentado
7. Lembre-se que o parecer é atuação consultiva e não judicial.

**FOCO PARA QUESTÕES DE PARECER:**
- Situações que exijam interpretação jurídica complexa
- Casos com lacunas legislativas ou conflitos normativos
- Questões que demandem análise jurisprudencial e da lei aprofundada
- Situações práticas de órgãos públicos ou entidades

Elabore um texto de apoio que permita a formulação de perguntas para um parecer técnico sobre {disciplina}.

**IMPORTANTE:** Retorne APENAS o texto de apoio solicitado, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "numero_perguntas"],
    template="""Você é um especialista em elaboração de questões para concursos públicos jurídicos.

Com base no TEXTO DE APOIO fornecido, elabore EXATAMENTE {numero_perguntas} perguntas estruturadas para um PARECER JURÍDICO na disciplina: {disciplina}.

**INSTRUÇÕES ESPECÍFICAS:**

1. Cada pergunta deve exigir análise jurídica aprofundada
2. Formule questões que demandem fundamentação técnica
3. Explore diferentes aspectos jurídicos do caso
4. Varie entre questões de análise, interpretação e orientação prática
5. Use linguagem técnica apropriada para pareceres
6. Cada pergunta deve permitir resposta estruturada e fundamentada

**ESTRUTURA DE CADA PERGUNTA PARA PARECER:**
- Solicitação de análise jurídica específica
- Pedido de fundamentação legal, jurisprudencial e doutrinária
- Orientação sobre procedimentos ou consequências
- Conclusão técnica sobre viabilidade ou legalidade

**FOCO PARA QUESTÕES DE PARECER:**
- Análise de legalidade de atos
- Interpretação de normas complexas
- Orientação para tomada de decisões
- Fundamentação técnica especializada
- Análise de riscos jurídicos

Retorne as {numero_perguntas} perguntas em formato de lista numerada, estruturadas como solicitações típicas de parecer.

**IMPORTANTE:** Retorne APENAS as perguntas solicitadas, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de padrão de resposta
PROMPT_PADRAO_RESPOSTA = PromptTemplate(
    input_variables=["disciplina", "texto_apoio"],
    template="""Você é um especialista em direito e elaboração de pareceres jurídicos para órgãos públicos.

**TEXTO DE APOIO:**
{texto_apoio}

Com base no TEXTO DE APOIO, elabore um PADRÃO DE RESPOSTA estruturado como PARECER TÉCNICO para a disciplina: {disciplina}

**INSTRUÇÕES ESPECÍFICAS:**

1. Estruture como um parecer jurídico formal
2. Use fundamentação doutrinária robusta
3. Cite jurisprudência dos tribunais superiores
4. Apresente fundamentação legal 
5. Inclua análise crítica e interpretativa
6. Apresente conclusão técnica clara
7. Mantenha linguagem formal e técnica
8. SEMPRE ofereça APENAS o texto do parecer, sem nenhum outro texto adicional

**ESTRUTURA DO PARECER (PADRÃO DE RESPOSTA):**

A seguinte estrutura é um padrão para a elaboração de pareceres jurídicos, visando servir como referência técnica para avaliação, com foco em rigor, fundamentação e clareza:
1. Cabeçalho
1.1. Processo Administrativo n.º (Número do processo administrativo ao qual o parecer se refere)
1.2. Parecer n.º (Número de identificação do parecer)
1.3. Interessado/Autoridade Consulente (Nome do interessado ou da autoridade que solicitou o parecer)
1.4. Assunto (Breve descrição do tema jurídico tratado no parecer)
2. Ementa
(Resumo conciso do conteúdo do parecer, destacando os pontos principais da análise e a conclusão)
3. Relatório
(Resumo da consulta e das questões jurídicas apresentadas para análise. Deve contextualizar o problema e os fatos relevantes que levaram à solicitação do parecer)
4. Fundamentação Jurídica
(Análise legal detalhada de cada questão jurídica levantada. Inclui a base doutrinária, citando autores e conceitos relevantes; a jurisprudência aplicável, com menção a decisões de tribunais superiores como STF e STJ; e a interpretação técnica das normas pertinentes. Demonstra rigor técnico e metodológico na abordagem do tema)
5. Conclusão
(Resposta objetiva a cada pergunta formulada na consulta. Apresenta uma orientação prática fundamentada e recomendações técnicas, indicando a viabilidade ou legalidade das situações analisadas e as possíveis consequências jurídicas)
6. Fechamento
(Local, data e assinatura do responsável pelo parecer. Pode incluir a identificação do setor ou órgão emissor).

**IMPORTANTE:** Retorne APENAS o texto do parecer, sem nenhum outro texto adicional."""
)

# PromptTemplate para geração de quesitos variáveis
PROMPT_QUESITOS_VARIAVEIS = PromptTemplate(
    input_variables=["numero_quesitos_variaveis"],
    template="""Você é um especialista em avaliação de questões jurídicas de concurso público.

Sua tarefa é gerar EXATAMENTE {numero_quesitos_variaveis} quesitos variáveis de avaliação baseados no padrão de resposta fornecido para uma questão tipo PARECER.

**INSTRUÇÕES ESPECÍFICAS:**

1. Analise cuidadosamente o padrão de resposta fornecido
2. Identifique os aspectos técnicos e jurídicos específicos do parecer
3. Crie {numero_quesitos_variaveis} quesitos que avaliem competências específicas demonstradas
4. Cada quesito deve ter conceitos de 0 a 4 (5 conceitos total)
5. Os conceitos devem ser progressivos e específicos para o conteúdo analisado

**FOCO DE AVALIAÇÃO PARA QUESTÕES PARECER:**
- Capacidade de análise jurídica aprofundada
- Qualidade da fundamentação legal e doutrinária
- Estrutura formal adequada do parecer
- Orientação prática clara ao órgão consultante
- Utilização de precedentes e jurisprudência
- Linguagem técnica apropriada
- Conclusão objetiva e fundamentada

**FORMATO DE RESPOSTA OBRIGATÓRIO (JSON):**
Exemplo:
{{
  "quesitos_variaveis": [
    {{
      "nome": "Nome do Primeiro Quesito",
      "conceito_0": "Descrição do conceito 0",
      "conceito_1": "Descrição do conceito 1", 
      "conceito_2": "Descrição do conceito 2",
      "conceito_3": "Descrição do conceito 3",
      "conceito_4": "Descrição do conceito 4"
    }},
    {{
      "nome": "Nome do Segundo Quesito",
      "conceito_0": "Descrição do conceito 0",
      "conceito_1": "Descrição do conceito 1",
      "conceito_2": "Descrição do conceito 2", 
      "conceito_3": "Descrição do conceito 3",
      "conceito_4": "Descrição do conceito 4"
    }}
  ]
}}

IMPORTANTE: 
- Retorne APENAS o JSON, sem texto adicional, comentários ou formatação markdown
- Gere {numero_quesitos_variaveis} quesitos específicos para adequada avaliação de pareceres
- Cada quesito deve focar em um aspecto específico da qualidade do parecer"""
)


def get_prompts_config():
    """
    Retorna a configuração completa de prompts para questões PARECER.
    
    Returns:
        dict: Dicionário contendo:
            - templates: Dict com os 4 PromptTemplates
            - numero_perguntas: Número de perguntas a gerar
            - numero_quesitos_variaveis: Número de quesitos variáveis
    """
    return {
        "templates": {
            "gerar_texto_apoio": PROMPT_TEXTO_APOIO,
            "gerar_perguntas": PROMPT_PERGUNTAS,
            "gerar_padrao_resposta": PROMPT_PADRAO_RESPOSTA,
            "gerar_quesitos_variaveis": PROMPT_QUESITOS_VARIAVEIS,
        },
        "numero_perguntas": NUMERO_PERGUNTAS,
        "numero_quesitos_variaveis": NUMERO_QUESITOS_VARIAVEIS,
    }

