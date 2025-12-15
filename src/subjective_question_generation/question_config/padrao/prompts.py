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

**GUARDRAILS DE SEGURANÇA (IMPORTANTE):**
- Garanta precisão técnica absoluta: não utilize teses jurídicas superadas ou inexistentes (ex: não alegue imprescritibilidade onde o STF já definiu prescritibilidade).
- Mantenha coerência com a jurisprudência atualizada dos Tribunais Superiores.
- Se a disciplina for Direito Constitucional, foque em temas constitucionais, mas com precisão técnica.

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
    input_variables=["disciplina", "texto_apoio", "numero_perguntas"],
    template="""Você é um especialista em elaboração de questões para concursos públicos jurídicos.

**TEXTO DE APOIO:**
{texto_apoio}

Com base no TEXTO DE APOIO acima, elabore EXATAMENTE {numero_perguntas} perguntas estruturadas para avaliar conhecimentos técnicos em {disciplina}.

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
    input_variables=["disciplina", "perguntas", "texto_apoio"],
    template="""Você é um especialista em elaboração de espelhos de correção para concursos públicos jurídicos no estilo PGE/AGU.

**TEXTO DE APOIO:**
{texto_apoio}

**PERGUNTAS:**
{perguntas}

**DISCIPLINA:** {disciplina}

**DIRETRIZES OBRIGATÓRIAS:**

1. ADERÊNCIA TOTAL AO ENUNCIADO:
- Jamais introduza fatos, requisitos jurídicos ou problemas que não constem do enunciado.
- Responda SOMENTE ao que foi perguntado.
- Se o enunciado é hipotético, não acrescente hipóteses novas.
- Evite: compensação financeira, custos adicionais, elementos fáticos inventados.

2. CORREÇÃO JURÍDICA E REALISMO:
- Utilize apenas fundamentos que existam na jurisprudência real do STF e no texto constitucional.
- Nunca afirme jurisprudência inexistente.
- Quando a análise envolver ADI estadual, trate como controle concentrado estadual.
- Aponte controvérsias reais, mas sem criar tese doutrinária inexistente.

3. ESTILO PGE/AGU (conciso, objetivo, sem doutrina excessiva):
- Linguagem institucional, impessoal e objetiva.
- Uso MÍNIMO de doutrina (apenas quando absolutamente necessário).
- Priorize: dispositivos constitucionais, princípios, precedentes centrais do STF (ex.: ADPF 186, RE 597.285).
- Evite: texto prolixo, parágrafos longos, repetições, citações doutrinárias ornamentais, estilo de TCC.

4. ESTRUTURA OBRIGATÓRIA DA RESPOSTA:
(1) Competência / Constitucionalidade formal: Identifique a competência pertinente e aponte eventual usurpação ou exercício regular.
(2) Constitucionalidade material: Analise princípios relevantes (igualdade, livre iniciativa, autonomia, razoabilidade). Se houver ações afirmativas, mencione apenas jurisprudência aplicável.
(3) Síntese conclusiva: Conclusão curta, clara e compatível com o enunciado. Sem criar fatos, sem exageros doutrinários.

5. EXTENSÃO:
- Produza respostas com 20 a 30 linhas.
- Evite excesso de detalhamento.

6. OBJETIVO:
- O texto final deve parecer um ESPELHO DE CORREÇÃO OFICIAL DE BANCA, não um artigo acadêmico.

**FORMATO DO TEXTO:**
- Apresente o texto em parágrafos corridos, sem listas numeradas ou com marcadores.
- Não use formatação markdown (negrito, itálico, listas).
- Apresente o texto de forma direta e contínua.

**IMPORTANTE:** Retorne APENAS o padrão de resposta, sem informações ou textos adicionais."""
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

