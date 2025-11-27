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
    template="""**TEXTO DE APOIO:**
{texto_apoio}

Com base na situação fática acima e disciplina {disciplina}, você deve elaborar 
1 comando específico para elaboração de apelação.

**ESTRUTURA ESPECÍFICA PARA APELAÇÃO:**
- Elabore 1 comando claro para elaboração da apelação
- O comando deve orientar a atuação como procurador na impugnação da sentença
- Exemplos: "Elabore a apelação para defender os interesses da Fazenda no caso." "Elabore a peça processual adequada para reforma da sentença"

- Foque em: estrutura dual, impugnação de vícios, fundamentação recursal

**CARACTERÍSTICAS DO COMANDO PARA APELAÇÃO:**
- Comando específico para IMPUGNAÇÃO DE SENTENÇA
- Orientação para demonstrar vícios processuais e de mérito
- Foco na estratégia recursal e técnica de apelação
- Ênfase na estrutura dual (interposição + razões)

**TÓPICOS DE AVALIAÇÃO PARA APELAÇÃO:**
- Estrutura dual da apelação
- Análise dos requisitos de admissibilidade
- Técnica recursal e teoria dos vícios
- Manejo de preliminares recursais
- Análise de prejudiciais de mérito
- Discussão de mérito e impugnação da sentença
- Pedidos de tutela de urgência e efeito suspensivo
- Estratégia recursal e teoria da causa madura

**ESTRUTURA DAS PERGUNTAS PARA APELACAO:**
{{pergunta: [pergunta]}}

**IMPORTANTE:** Retorne APENAS o JSON, sem texto adicional, comentários ou formatação markdown.
O JSON deve conter exatamente 1 comando conforme especificado."""
)

# PromptTemplate para geração de padrão de resposta
PROMPT_PADRAO_RESPOSTA = PromptTemplate(
    input_variables=["disciplina", "texto_apoio"],
    template="""Com base no TEXTO DE APOIO, elabore uma estrutura completa de resposta para uma APELAÇÃO para a disciplina: {disciplina}

**TEXTO DE APOIO:**
{texto_apoio}

**INSTRUÇÕES ESSENCIAIS PARA APELAÇÃO:**

Foque na defesa completa do ente público em processo já existente com sentença desfavorável. Desenvolva estratégia recursal que combine preliminares e mérito de forma integrada. Priorize a apresentação de preliminares recursais quando identificados vícios processuais (error in procedendo), prejudiciais de mérito quando cabíveis, e defesa de mérito robusta com impugnação dos fundamentos da sentença (error in judicando). Estruture toda a peça recursal aplicando o princípio da eventualidade. Utilize adequadamente as prerrogativas processuais da Fazenda Pública. Demonstre técnica específica de apelação com fundamentação legal, doutrinária e jurisprudencial. Organize a peça de forma lógica, persuasiva e tecnicamente adequada.

**ESTRUTURA ESSENCIAL DA APELAÇÃO:**

O padrão de resposta deve conter duas partes estruturais obrigatórias:

Parte I - Petição de Interposição: contendo endereçamento ao juízo a quo, qualificação completa das partes (apelante e apelado), identificação clara da peça como apelação, pedido de retratação nos casos em que couber, solicitação de intimação da parte contrária para contrarrazões, pedido de remessa dos autos ao tribunal, e fechamento adequado.

Parte II - Razões Recursais: contendo endereçamento ao tribunal competente, relatório dos fatos e do processo até a sentença, demonstração dos requisitos de admissibilidade (cabimento, tempestividade com observância do prazo diferenciado da Fazenda Pública, preparo ou sua dispensa quando aplicável, interesse recursal e legitimidade), desenvolvimento do direito com apresentação de preliminares recursais fundamentadas quando identificados vícios processuais, análise de prejudiciais de mérito como prescrição e decadência quando cabíveis, impugnação específica e fundamentada dos fundamentos da sentença recorrida tanto em preliminares quanto em mérito, análise de pedido de efeito suspensivo ou tutela recursal quando necessário com fundamentação em fumus boni iuris e periculum in mora, formulação de pedidos organizados aplicando o princípio da eventualidade, e fechamento técnico adequado.

**ELEMENTOS TÉCNICOS OBRIGATÓRIOS:**
Demonstre impugnação específica dos fundamentos da sentença recorrida, aplique o princípio da eventualidade em toda a estrutura recursal, utilize adequadamente as prerrogativas da Fazenda Pública, fundamente as preliminares recursais de forma técnica quando cabíveis, desenvolva a impugnação de mérito de forma robusta e específica com citação de legislação, doutrina e jurisprudência dos tribunais superiores, analise a aplicação da teoria da causa madura quando pertinente.

**FORMATO DO TEXTO:**
- Apresente o texto em parágrafos corridos dentro de cada parte
- Mantenha apenas as divisões estruturais essenciais (Parte I - Petição de Interposição e Parte II - Razões Recursais)
- Não use listas numeradas ou com marcadores
- Não use formatação markdown excessiva
- Seja conciso e objetivo, focando nos elementos jurídicos e processuais essenciais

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

**OBSERVAÇÃO GERAL:**
A apelação também pode ensejar pedido de efeito suspensivo, mas a peculiaridade é que, por conta do art. 1.012 do cpc, a apelação ja tem efeito suspensivo como regra. Pedir efeito suspensivo necessiatq eu a situação se enquadre no art. 1012, § 1º, que diz as hipóteses em que a apelação nao terá efeito suspensivo + demonstração de fumus boni iuris e priculum in mora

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

**IMPORTANTE:** 
- Retorne SOMENTE um JSON válido 
- NÃO adicione texto, comentários ou formatação markdown
- Use exatamente {numero_quesitos_variaveis} quesitos para avaliação de apelacao"""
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

