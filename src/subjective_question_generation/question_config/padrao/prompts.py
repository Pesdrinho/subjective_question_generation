"""
Configuração de prompts para questões PADRÃO.

Este módulo define os PromptTemplates do Langchain para geração
de questões jurídicas do tipo PADRÃO.
"""

from langchain_core.prompts import PromptTemplate

# Configurações
NUMERO_PERGUNTAS = 2
NUMERO_QUESITOS_VARIAVEIS = 2

# PromptTemplate para geração de texto de apoio
PROMPT_TEXTO_APOIO = PromptTemplate(
    input_variables=["disciplina"],
    template="""Você é um especialista em direito para concursos públicos. 

Sua tarefa é criar um TEXTO DE APOIO contextualizado para uma questão jurídica prática da disciplina: {disciplina}

**INSTRUÇÕES ESPECÍFICAS:**

1. Crie um caso jurídico realista e prático
2. Inclua elementos suficientes para embasar perguntas técnicas
3. Use linguagem clara e adequada ao nível de concurso público
4. Foque nos aspectos práticos da disciplina
5. O texto deve ter entre 150-300 palavras
6. Apresente situações que exijam análise jurídica técnica

**FOCO PARA QUESTÕES PADRÃO:**
- Aplicação prática de institutos jurídicos
- Situações cotidianas na prática jurídica
- Casos que demandem conhecimento técnico consolidado
- Aspectos doutrinários e jurisprudenciais relevantes

Elabore um texto de apoio que permita a formulação de perguntas técnicas e práticas sobre {disciplina}.

**IMPORTANTE:** Retorne APENAS o texto de apoio solicitado, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "numero_perguntas"],
    template="""Você é um especialista em elaboração de questões para concursos públicos jurídicos.

Com base no TEXTO DE APOIO fornecido, elabore EXATAMENTE {numero_perguntas} perguntas estruturadas para avaliar conhecimentos técnicos em {disciplina}.

**INSTRUÇÕES ESPECÍFICAS:**

1. Cada pergunta deve ser clara, objetiva e tecnicamente precisa
2. Explore diferentes aspectos do caso apresentado no texto de apoio
3. Varie os níveis de complexidade (básico, intermediário, avançado)
4. Foque em aplicação prática dos conceitos jurídicos
5. Use linguagem técnica apropriada para concurso público
6. Cada pergunta deve permitir resposta discursiva aprofundada

**ESTRUTURA DE CADA PERGUNTA:**
- Enunciado claro referenciando o caso
- Comando específico sobre o que deve ser analisado
- Foco em aspectos técnicos da disciplina

**FOCO PARA QUESTÕES PADRÃO:**
- Domínio de conceitos fundamentais
- Aplicação prática da legislação
- Análise de jurisprudência relevante
- Resolução de problemas jurídicos concretos

Retorne as {numero_perguntas} perguntas em formato de lista numerada.

**IMPORTANTE:** Retorne APENAS as perguntas solicitadas, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de padrão de resposta
PROMPT_PADRAO_RESPOSTA = PromptTemplate(
    input_variables=["disciplina", "texto_apoio", "numero_perguntas", "numero_quesitos_variaveis"],
    template="""Você é um especialista em direito e elaboração de padrões de resposta para concursos públicos.

Com base no TEXTO DE APOIO e nas PERGUNTAS fornecidas, elabore um PADRÃO DE RESPOSTA técnico e detalhado para a disciplina: {disciplina}.

**TEXTO DE APOIO:**
{texto_apoio}

**INFORMAÇÕES IMPORTANTES PARA A ELABORAÇÃO:**
- Número de perguntas a serem respondidas: {numero_perguntas}
- Número de quesitos variáveis de avaliação: {numero_quesitos_variaveis}

**INSTRUÇÕES ESPECÍFICAS:**

1. Responda cada uma das {numero_perguntas} perguntas de forma sequencial e completa, identificando claramente a resposta de cada uma.
2. Utilize fundamentação doutrinária e jurisprudencial sempre que aplicável, citando autores e decisões relevantes.
3. Cite a legislação pertinente de forma precisa, indicando artigos, leis ou dispositivos normativos relacionados.
4. Mantenha linguagem técnica, objetiva e adequada ao contexto de concursos públicos.
5. Estruture as respostas de forma didática, clara e organizada, facilitando a avaliação por quesitos.
6. Inclua análise crítica e contextualização quando necessário, demonstrando domínio avançado do tema.

**ESTRUTURA SUGERIDA DO PADRÃO DE RESPOSTA:**
- Resposta direta e individualizada para cada pergunta
- Fundamentação legal (legislação aplicável)
- Base doutrinária (autores ou conceitos relevantes)
- Jurisprudência (quando aplicável)
- Conclusão técnica e síntese dos principais pontos

**FOCO PARA QUESTÕES PADRÃO:**
- Precisão técnica e jurídica em cada resposta
- Clareza na exposição dos conceitos e argumentos
- Aplicação prática adequada dos institutos jurídicos
- Cobertura completa dos temas abordados nas {numero_perguntas} perguntas
- Atualização legislativa e jurisprudencial

Elabore um padrão de resposta que sirva como referência técnica para avaliação de respostas dos candidatos, considerando que serão avaliados por {numero_quesitos_variaveis} quesitos variáveis de correção.

**IMPORTANTE:** Retorne APENAS o padrão de resposta solicitado, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de quesitos variáveis
PROMPT_QUESITOS_VARIAVEIS = PromptTemplate(
    input_variables=["numero_quesitos_variaveis"],
    template="""Você é um especialista em avaliação de questões jurídicas de concurso público.

Sua tarefa é gerar EXATAMENTE {numero_quesitos_variaveis} quesitos variáveis de avaliação baseados no padrão de resposta fornecido.

**INSTRUÇÕES ESPECÍFICAS:**

1. Analise cuidadosamente o padrão de resposta fornecido
2. Identifique os aspectos técnicos e jurídicos mais importantes abordados
3. Crie {numero_quesitos_variaveis} quesitos que avaliem competências específicas demonstradas na resposta
4. Cada quesito deve ter conceitos de 0 a 4 (5 conceitos total)
5. Os conceitos devem ser progressivos e específicos para o conteúdo analisado

**FOCO DE AVALIAÇÃO PARA QUESTÕES PADRÃO:**
- Domínio técnico da disciplina jurídica
- Aplicação prática dos conceitos
- Atualização jurisprudencial e legislativa
- Clareza na exposição técnica
- Cobertura temática adequada

**FORMATO DE RESPOSTA OBRIGATÓRIO (JSON):**
Exemplo:
{{
  "quesitos_especificos": [
    {{
      "quesito_variavel": "Nome do Primeiro Quesito",
      "criterios": {{
        "conceito_0": "Descrição do conceito 0",
        "conceito_1": "Descrição do conceito 1", 
        "conceito_2": "Descrição do conceito 2",
        "conceito_3": "Descrição do conceito 3",
        "conceito_4": "Descrição do conceito 4"
      }}
    }},
    {{
      "quesito_variavel": "Nome do Segundo Quesito",
      "criterios": {{
        "conceito_0": "Descrição do conceito 0",
        "conceito_1": "Descrição do conceito 1",
        "conceito_2": "Descrição do conceito 2", 
        "conceito_3": "Descrição do conceito 3",
        "conceito_4": "Descrição do conceito 4"
      }}
    }}
  ]
}}

IMPORTANTE: Retorne APENAS o JSON, sem texto adicional, comentários ou formatação markdown."""
)


def get_prompts_config():
    """
    Retorna a configuração completa de prompts para questões PADRÃO.
    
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

