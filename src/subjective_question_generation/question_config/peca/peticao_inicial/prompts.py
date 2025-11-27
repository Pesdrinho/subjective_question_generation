"""
Configuração de prompts para PETIÇÃO INICIAL.

Este módulo define os PromptTemplates do Langchain para geração
de questões sobre petição inicial.
"""

from langchain_core.prompts import PromptTemplate

# Configurações
NUMERO_PERGUNTAS = 1
NUMERO_QUESITOS_VARIAVEIS = 8

# PromptTemplate para geração de texto de apoio
PROMPT_TEXTO_APOIO = PromptTemplate(
    input_variables=["disciplina"],
    template="""Você é um especialista em direito processual e advocacia para concursos públicos.

Sua tarefa é criar um TEXTO DE APOIO contextualizado para uma questão sobre PETIÇÃO INICIAL na disciplina: {disciplina}

**INSTRUÇÕES ESPECÍFICAS:**

1. Crie um caso jurídico complexo que demande ajuizamento em que o ente público será o autor
2. Inclua elementos fáticos suficientes para fundamentar pedidos
3. Apresente situações que exijam análise de pressupostos processuais
4. Use linguagem técnica apropriada para peças processuais
5. O texto deve ter entre 250-400 palavras
6. Inclua elementos sobre legitimidade, interesse e possibilidade jurídica

**FOCO PARA PETIÇÕES INICIAIS:**
- Situações que demandem estratégia processual
- Casos com questões de competência e procedimento
- Elementos para análise de tutela provisória
- Aspectos técnicos de peticionamento
- Questões de direito material e processual

O texto de apoio deve ser uma narrativa contínua, em parágrafos, sem títulos, listas, numeração ou marcações explícitas de tópicos.
Evite frases que expliquem a própria organização do texto (como "serão analisados os seguintes pontos" ou expressões semelhantes); apenas descreva os fatos e o contexto processual de forma integrada.
Não apresente respostas prontas, teses jurídicas completas ou conclusões explícitas sobre o que deve ser decidido; limite-se a expor o cenário fático e processual necessário para futuras perguntas, sem sugerir qual seria a solução correta.

Elabore um texto de apoio que permita a formulação de perguntas técnicas sobre elaboração de petição inicial em {disciplina}.

**IMPORTANTE:** Retorne APENAS o texto de apoio solicitado, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "texto_apoio", "numero_perguntas"],
    template="""Você é um especialista em elaboração de questões para concursos públicos jurídicos.

**TEXTO DE APOIO:**
{texto_apoio}

Com base no TEXTO DE APOIO acima, elabore EXATAMENTE {numero_perguntas} pergunta estruturadas sobre PETIÇÃO INICIAL na disciplina: {disciplina}.

**INSTRUÇÕES ESPECÍFICAS:**

1. Cada pergunta deve abordar aspectos técnicos de peticionamento
2. Explore questões de estratégia processual e técnica
3. Varie entre aspectos processuais e de direito material
4. Inclua análise de pressupostos e condições da ação
5. Use linguagem técnica apropriada para advocacia
6. Cada pergunta deve permitir resposta prática e fundamentada

**ESTRUTURA DAS PERGUNTAS PARA PETIÇÃO INICIAL:**
- Análise de estratégia processual adequada
- Fundamentação de pedidos e causa de pedir
- Aspectos técnicos de competência e procedimento
- Análise de tutela de urgência
- Questões de legitimidade e interesse processual

**FOCO PARA PETIÇÕES INICIAIS:**
- Técnica de peticionamento
- Estratégia processual
- Fundamentação legal adequada
- Análise de viabilidade da demanda
- Aspectos procedimentais específicos

**ESTRUTURA DAS PERGUNTAS PARA PETIÇÃO INICIAL:**
{{pergunta: [pergunta]}}

Retorne {numero_perguntas} pergunta em formato de lista numerada, focadas na elaboração técnica de petição inicial.

**IMPORTANTE:** Retorne APENAS o JSON, sem texto adicional, comentários ou formatação markdown.
O JSON deve conter exatamente {numero_perguntas} perguntas conforme especificado."""
)

# PromptTemplate para geração de padrão de resposta
PROMPT_PADRAO_RESPOSTA = PromptTemplate(
    input_variables=["disciplina", "texto_apoio"],
    template="""Você é um especialista em direito processual e advocacia para concursos públicos.

Com base no TEXTO DE APOIO, elabore um PADRÃO DE RESPOSTA técnico para PETIÇÃO INICIAL na disciplina: {disciplina}

**TEXTO DE APOIO:**
{texto_apoio}

**INSTRUÇÕES ESSENCIAIS:**

1. Estruture as respostas como orientações técnicas de peticionamento
2. Use fundamentação processual e de direito material de forma integrada
3. Inclua estratégia processual adequada ao caso concreto
4. Cite jurisprudência, doutrina e dispositivos legais aplicáveis de forma precisa
5. Mantenha foco prático e técnico na elaboração da peça
6. Inclua análise de riscos, alternativas e viabilidade processual

**ESTRUTURA ESSENCIAL DA PETIÇÃO INICIAL:**

O padrão de resposta deve conter os elementos essenciais de uma petição inicial: análise preliminar abordando pressupostos processuais, condições da ação, competência e procedimento adequado; estratégia processual com fundamentação completa da causa de pedir, estruturação técnica dos pedidos, análise de cabimento de tutela de urgência quando aplicável, e identificação das questões probatórias relevantes; aspectos técnicos incluindo fundamentação legal específica com citação de dispositivos aplicáveis, jurisprudência dos tribunais superiores quando pertinente, doutrina relevante, e precedentes vinculantes; orientações práticas sobre técnica de redação da peça, documentos necessários para instrução, observância de prazos e formalidades processuais, análise de riscos processuais e alternativas estratégicas.

**FORMATO DO TEXTO:**
- Apresente o texto em parágrafos corridos dentro de cada seção
- Mantenha apenas as divisões estruturais essenciais da petição inicial
- Não use listas numeradas ou com marcadores
- Não use formatação markdown excessiva (negrito, itálico)
- Seja conciso e objetivo, focando nos elementos jurídicos e técnicos essenciais
- Demonstre precisão técnica processual e estratégia adequada ao caso

**IMPORTANTE:** Retorne APENAS o texto da petição inicial, sem nenhum outro texto adicional."""
)

# PromptTemplate para geração de quesitos variáveis
PROMPT_QUESITOS_VARIAVEIS = PromptTemplate(
    input_variables=["numero_quesitos_variaveis"],
    template="""Você é um especialista em avaliação de questões jurídicas de concurso público.

Sua tarefa é gerar EXATAMENTE {numero_quesitos_variaveis} quesitos variáveis de avaliação para uma PETIÇÃO INICIAL.

**CONTEXTO:** Use o padrão de resposta fornecido como base para criar quesitos específicos e técnicos.

**QUESITOS OBRIGATÓRIOS PARA PETIÇÕES INICIAIS:**
1. Estratégia Processual e Timing Adequado
2. Análise de Legitimidade e Interesse Processual  
3. Formulação Técnica de Pedidos e Causa de Pedir
4. Fundamentação Legal e Doutrinária
5. Técnica de Peticionamento e Capacidade Persuasiva
6. Análise de Tutela de Urgência (quando aplicável)
7. Aspectos Procedimentais e de Competência
8. Documentação e Aspectos Probatórios


**FORMATO DE RESPOSTA OBRIGATÓRIO:**
{{
  "quesitos_especificos": [
    {{
      "quesito_variavel": "Síntese da pergunta",
      "criterios": {{
        "conceito_0": "Nível mais baixo do quesito, apresentando falhas grotescas ou ausência total",
        "conceito_1": "Nível intermediário, com falhas de estrutura ou lógica",
        "conceito_2": "Nível médio, com falhas de estrutura ou lógica",
        "conceito_3": "Nível alto, demonstrando excelente conhecimento e domínio técnico",
        "conceito_4": "Nível excelente, demonstrando conhecimento avançado e domínio técnico"
      }}
    }}
  ]
}}

**IMPORTANTE:** 
- Retorne SOMENTE um JSON válido 
- NÃO adicione texto, comentários ou formatação markdown
- Use exatamente {numero_quesitos_variaveis} quesitos
- Gere exatamente {numero_quesitos_variaveis} quesitos jurídicos específicos para avaliação de petição inicial"""
)


def get_prompts_config():
    """
    Retorna a configuração completa de prompts para PETIÇÃO INICIAL.
    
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

