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

**GUARDRAILS DE SEGURANÇA (IMPORTANTE):**
- Garanta precisão técnica absoluta nas teses jurídicas apresentadas.
- Evite criar situações que contradigam frontalmente súmulas vinculantes ou jurisprudência consolidada, a menos que o objetivo seja a distinção (distinguishing).
- O caso deve permitir uma solução técnica viável.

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
    input_variables=["disciplina", "texto_apoio", "numero_perguntas"],
    template="""Você é um especialista em elaboração de questões para concursos públicos jurídicos.

**TEXTO DE APOIO:**
{texto_apoio}

Com base no TEXTO DE APOIO acima, elabore EXATAMENTE {numero_perguntas} perguntas estruturadas para um PARECER JURÍDICO na disciplina: {disciplina}.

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
- O parecer é atuação consultiva e não judicial.

2. CORREÇÃO JURÍDICA E REALISMO:
- Utilize apenas fundamentos que existam na jurisprudência real do STF/STJ e no texto constitucional/legal.
- Nunca afirme jurisprudência inexistente.
- Aponte controvérsias reais, mas sem criar tese doutrinária inexistente.

3. ESTILO PGE/AGU (conciso, objetivo, sem doutrina excessiva):
- Linguagem institucional, impessoal e objetiva.
- Uso MÍNIMO de doutrina (apenas quando absolutamente necessário).
- Priorize: dispositivos constitucionais/legais, princípios, precedentes centrais dos tribunais superiores.
- Evite: texto prolixo, parágrafos longos, repetições, citações doutrinárias ornamentais.

4. ESTRUTURA OBRIGATÓRIA DO PARECER:
(1) Cabeçalho: processo administrativo, número do parecer, interessado/autoridade consulente e assunto.
(2) Ementa: resumo conciso do conteúdo e conclusão.
(3) Relatório: resumo da consulta, contextualizando o problema e os fatos relevantes.
(4) Fundamentação Jurídica:
    - Competência / Constitucionalidade formal: identifique a competência e aponte usurpação ou exercício regular.
    - Constitucionalidade/legalidade material: analise princípios relevantes (igualdade, livre iniciativa, autonomia, razoabilidade).
    - Base legal com dispositivos aplicáveis e jurisprudência quando pertinente.
(5) Conclusão: resposta objetiva, curta e clara, compatível com o enunciado. Orientação prática sem criar fatos.
(6) Fechamento: local, data e identificação.

5. EXTENSÃO:
- Produza resposta com 20 a 30 linhas na fundamentação e conclusão.
- Evite excesso de detalhamento.

6. OBJETIVO:
- O texto final deve parecer um ESPELHO DE CORREÇÃO OFICIAL DE BANCA, não um artigo acadêmico.

**FORMATO DO TEXTO:**
- Apresente o texto em parágrafos corridos dentro de cada seção.
- Mantenha as divisões estruturais essenciais do parecer.
- Não use listas numeradas ou com marcadores dentro das seções.
- Não use formatação markdown excessiva.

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

