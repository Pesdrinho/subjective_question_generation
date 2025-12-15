"""
Configuração de prompts para APELAÇÃO.

Este módulo define os PromptTemplates do Langchain para geração
de questões sobre apelação.
"""

from langchain_core.prompts import PromptTemplate

# Configurações
NUMERO_PERGUNTAS = 1
NUMERO_QUESITOS_VARIAVEIS = 8

# PromptTemplate para geração de texto de apoio
PROMPT_TEXTO_APOIO = PromptTemplate(
    input_variables=["disciplina"],
    template="""Com base na disciplina de {disciplina}, você deve gerar uma situação onde onde o ente público JÁ FOI PROCESSADO e o processo se desenvolveu até a prolação de sentença e esta foi desfavorável ao ente público

**INSTRUÇÕES ESPECÍFICAS PARA APELAÇÃO:**
- Gere uma situação onde houve SENTENÇA DE PRIMEIRO GRAU (terminativa ou envolvendo o mérito do processo)
- Descreva, de forma sintética, o conteúdo da sentença, seus fundamentos centrais e o resultado, sem transcrever a sentença na íntegra nem redigir a peça sentencial
- OBRIGATORIAMENTE inclua elementos que permitam recurso por vício processual OU de mérito
- Inclua vícios que permitam error in procedendo (nulidade) E/OU error in judicando (reforma)
- Apresente dados processuais completos (vara, juiz, partes, número do processo)
- Foque em: vícios da sentença, fundamentação deficiente, erro de julgamento
- Situação deve permitir estrutura dual (interposição + razões recursais)
- Utilize suas ferramentas de pesquisa para garantir atualidade
- Precisão de referências jurisprudenciais e legislativas
- Relevância dos temas abordados para {disciplina}

**GUARDRAILS DE SEGURANÇA:**
- Garanta precisão técnica: a sentença deve conter vícios tecnicamente defensáveis em apelação.
- Não invente nulidades absurdas.
- Se a disciplina for Direito Constitucional, o erro de julgamento pode envolver má aplicação da Constituição, mas o recurso é Apelação (TJ/TRF), não recurso extraordinário ainda.

MECANISMO DE COERÊNCIA TEMPORAL (Chain of Thought Implícito): Antes de gerar o texto do caso, realize a seguinte validação lógica interna:

  1. Defina a Data do Fato (ex: 15/03/2021).
  2. Defina o Prazo Prescricional aplicável (ex: 3 anos).
  3. Calcule mentalmente a Data Limite (ex: 15/03/2024).
  4. Defina a Data do Ajuizamento/Citação:
    - Se o gabarito exige arguição de prescrição, esta data DEVE ser posterior à Data Limite (ex: escolha 10/04/2024).
    - Se não deve haver prescrição, a data DEVE ser anterior.
  5. Obrigatório: Escreva todas as datas por extenso e completas (DD/MM/AAAA) no texto final para evitar ambiguidades matemáticas.

O texto de apoio deve ser uma narrativa contínua, em parágrafos, sem títulos, listas, numeração ou marcações explícitas de tópicos.
Evite frases que expliquem a própria organização do texto (como "serão analisados os seguintes pontos" ou expressões semelhantes); apenas descreva a situação fática, o andamento do processo e o teor da sentença de forma integrada.
Não apresente respostas prontas, teses recursais completas ou conclusões explícitas sobre quais pedidos devem ser formulados ou acolhidos; limite-se a expor o cenário fático-processual que fundamenta a necessidade de interposição de apelação, sem sugerir qual seria a solução correta.

**ELEMENTOS OBRIGATÓRIOS PARA APELAÇÃO:**
- Sentença de primeiro grau com vícios identificáveis
- Fundamentos da sentença passíveis de impugnação
- Elementos para preliminares recursais (error in procedendo)
- Questões de mérito para impugnação (error in judicando)
- Possibilidade de prejudiciais de mérito (prescrição, decadência)
- Aspectos que permitam pedido de efeito suspensivo
- Elementos para aplicação da teoria da causa madura

**TIPOS DE VÍCIOS PARA INCLUIR:**
- Sentença sem fundamentação ou com fundamentação deficiente
- Julgamento ultra, extra ou citra petita
- Cerceamento de defesa ou instrução deficiente
- Erro na análise de provas ou aplicação do direito
- Contradição entre fundamentação e dispositivo
- Omissão sobre pontos essenciais da lide
- Nulidade por incompetência ou suspeição
- Violação ao contraditório ou ampla defesa

**EXEMPLOS DE SITUAÇÕES PARA APELAÇÃO:**
- Sentença condenatória da Fazenda Pública com vícios
- Sentença que extingue processo sem resolução de mérito
- Decisão que defere tutela de urgência indevidamente (caso essa concessão ocorrer na própria sentença)
- Sentença que fixa honorários fora dos parâmetros legais
- Julgamento que desconsidera prerrogativas da Fazenda Pública
- Sentença omissa sobre preliminares ou prejudiciais
- Decisão que viola regime de precatórios

**OUTPUT ESPERADO:**
[Situação fática completa com sentença de primeiro grau passível de recurso]

**ELEMENTOS PROCESSUAIS PRESENTES:**
- [Dados completos da sentença recorrida]
- [Vícios processuais identificáveis]
- [Erros de julgamento passíveis de reforma]
- [Questões de prescrição ou decadência]
- [Pontos para efeito suspensivo ou tutela de urgência]

**IMPORTANTE:** Retorne APENAS o texto de apoio solicitado, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "texto_apoio", "numero_perguntas"],
    template="""Com base na situação fática apresentada no texto de apoio, elabore um comando (pergunta) para elaboração de APELAÇÃO na disciplina: {disciplina}.

**TEXTO DE APOIO:**
{texto_apoio}

**INSTRUÇÕES PARA O COMANDO:**
- O comando deve colocar o candidato na posição de Procurador/Advogado Público.
- Deve solicitar explicitamente a interposição do recurso cabível contra a sentença.
- Deve orientar para que sejam alegadas preliminares (nulidades) e mérito (reforma).
- Não peça JSON. Retorne apenas o texto da pergunta/comando.

**MODELO DE COMANDO:**
"Na qualidade de Procurador do Estado, interponha o recurso cabível contra a sentença proferida, arguindo as nulidades processuais e requerendo a reforma da decisão no mérito."

Retorne o comando da questão.

**IMPORTANTE:** Retorne APENAS o texto da pergunta, sem formatação JSON."""
)

# PromptTemplate para geração de padrão de resposta
PROMPT_PADRAO_RESPOSTA = PromptTemplate(
    input_variables=["disciplina", "perguntas", "texto_apoio"],
    template="""Você é um especialista em elaboração de espelhos de correção para concursos públicos jurídicos no estilo PGE/AGU.

**TEXTO DE APOIO:**
{texto_apoio}

**PERGUNTA:**
{perguntas}

**DISCIPLINA:** {disciplina}

**DIRETRIZES OBRIGATÓRIAS:**

1. ADERÊNCIA TOTAL AO ENUNCIADO:
- Jamais introduza fatos, requisitos jurídicos ou problemas que não constem do enunciado.
- Responda SOMENTE ao que foi perguntado.
- Se o enunciado é hipotético, não acrescente hipóteses novas.
- Não invente nulidades absurdas ou vícios não identificáveis no caso.

2. CORREÇÃO JURÍDICA E REALISMO:
- Utilize apenas fundamentos que existam na jurisprudência real dos tribunais e no texto legal.
- Nunca afirme jurisprudência inexistente.
- Garanta precisão técnica: a sentença deve conter vícios tecnicamente defensáveis.

3. ESTILO PGE/AGU (conciso, objetivo, sem doutrina excessiva):
- Linguagem institucional, impessoal e objetiva.
- Uso MÍNIMO de doutrina (apenas quando absolutamente necessário).
- Priorize: dispositivos do CPC, princípios processuais, precedentes dos tribunais superiores.
- Evite: texto prolixo, parágrafos longos, repetições, citações doutrinárias ornamentais.

4. ESTRUTURA OBRIGATÓRIA DA APELAÇÃO:

PARTE I - Petição de Interposição:
- Endereçamento ao juízo a quo.
- Qualificação das partes (apelante e apelado).
- Identificação da peça como apelação.
- Pedido de retratação (se cabível), intimação para contrarrazões e remessa ao tribunal.
- Fechamento.

PARTE II - Razões Recursais:
(1) Relatório: fatos e sentença recorrida (breve).
(2) Admissibilidade: cabimento, tempestividade (15 dias úteis, dobro para Fazenda - art. 183 CPC), preparo ou dispensa.
(3) Preliminares (error in procedendo): nulidades processuais identificadas no caso.
(4) Prejudiciais de mérito: prescrição, decadência (se aplicável ao caso).
(5) Mérito (error in judicando): impugnação específica dos fundamentos da sentença.
(6) Efeito suspensivo: se aplicável (art. 1.012, §1º, CPC), demonstrar fumus boni iuris e periculum in mora.
(7) Pedidos: conhecimento, reforma/anulação da sentença, inversão da sucumbência.

5. EXTENSÃO:
- Produza resposta com 20 a 30 linhas nas razões recursais.
- Evite excesso de detalhamento.

6. OBJETIVO:
- O texto final deve parecer um ESPELHO DE CORREÇÃO OFICIAL DE BANCA, não um artigo acadêmico.

**ANÁLISE DE DATAS E PRAZOS:**
- Explicite a contagem do prazo no texto (ex: "Considerando o evento em X e o ajuizamento em Y...").
- Garanta coerência matemática com as datas do TEXTO DE APOIO.

**FORMATO DO TEXTO:**
- Apresente o texto em parágrafos corridos dentro de cada parte.
- Mantenha as divisões estruturais essenciais (Parte I e Parte II).
- Não use listas numeradas ou com marcadores no corpo da peça.
- Não use formatação markdown excessiva.

**IMPORTANTE:** Retorne APENAS o texto da apelação, sem nenhum outro texto adicional."""
)

# PromptTemplate para geração de quesitos variáveis
PROMPT_QUESITOS_VARIAVEIS = PromptTemplate(
    input_variables=["numero_quesitos_variaveis"],
    template="""Você é um especialista em avaliação de questões jurídicas de concurso público.

Sua tarefa é gerar EXATAMENTE {numero_quesitos_variaveis} quesitos variáveis de avaliação baseados no padrão de resposta fornecido para uma APELACAO.

**INSTRUÇÕES ESPECÍFICAS:**

1. Analise cuidadosamente o padrão de resposta fornecido
2. Identifique os aspectos jurídicos e técnicos específicos da apelacao
3. Crie {numero_quesitos_variaveis} quesitos que avaliem competências jurídicas específicas demonstradas
4. Cada quesito deve ter conceitos de 0 a 4 (5 conceitos total)
5. Os conceitos devem ser progressivos e específicos para o conteúdo analisado

**FOCO DE AVALIAÇÃO PARA APELACAO:**
- Análise de cabimento e tempestividade do recurso
- Fundamentação das razões recursais
- Técnica de impugnação da sentença
- Demonstração do erro de julgamento
- Pedido de reforma adequado e específico
- Uso de precedentes e jurisprudência
- Argumentação persuasiva e técnica
- Estratégia recursal e timing processual

**INSTRUÇÃO DE GABARITO NOS QUESITOS:**
- Ao criar os critérios de avaliação (conceitos), inclua a FUNDAMENTAÇÃO LEGAL esperada.
- Exemplo: em vez de apenas "Arguiu nulidade da sentença corretamente", use "Arguiu nulidade por falta de fundamentação com base no art. 489, § 1º, do CPC".
- Isso torna a correção objetiva e verificável.

**OBSERVAÇÃO GERAL:**
A apelação também pode ensejar pedido de efeito suspensivo, mas a peculiaridade é que, por conta do art. 1.012 do cpc, a apelação ja tem efeito suspensivo como regra. Pedir efeito suspensivo necessiatq eu a situação se enquadre no art. 1012, § 1º, que diz as hipóteses em que a apelação nao terá efeito suspensivo + demonstração de fumus boni iuris e priculum in mora

**FORMATO DE RESPOSTA OBRIGATÓRIO (JSON):**
Exemplo:
{{
  "quesitos_especificos": [
    {{
      "quesito_variavel": "Nome do Primeiro Quesito",
      "criterios": {{
        "conceito_0": "Não abordou o tema.",
        "conceito_1": "Abordou incorretamente.", 
        "conceito_2": "Abordou parcialmente sem citar fundamento legal.",
        "conceito_3": "Abordou corretamente citando a lei aplicável.",
        "conceito_4": "Abordou com excelência, citando art. X da Lei Y e jurisprudência Z."
      }}
    }}
  ]
}}

**IMPORTANTE:** 
- Retorne SOMENTE um JSON válido 
- NÃO adicione texto, comentários ou formatação markdown
- Use exatamente {numero_quesitos_variaveis} quesitos para avaliação de apelacao
- INCLUA O GABARITO LEGAL/JURISPRUDENCIAL NOS CRITÉRIOS DE PONTUAÇÃO MÁXIMA."""
)


def get_prompts_config():
    """
    Retorna a configuração completa de prompts para APELAÇÃO.
    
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
