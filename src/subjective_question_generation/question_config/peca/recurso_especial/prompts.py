"""
Configuração de prompts para RECURSO ESPECIAL.

Este módulo define os PromptTemplates do Langchain para geração
de questões sobre recurso especial.
"""

from langchain_core.prompts import PromptTemplate

# Configurações
NUMERO_PERGUNTAS = 1
NUMERO_QUESITOS_VARIAVEIS = 8

# PromptTemplate para geração de texto de apoio
PROMPT_TEXTO_APOIO = PromptTemplate(
    input_variables=["disciplina"],
    template="""Com base na disciplina de {disciplina}, você deve gerar uma situação fática que resultou em um
ACÓRDÃO desfavorável proferido por Tribunal de Justiça ou Tribunal Regional Federal que NECESSARIAMENTE 
enseja Recurso Especial para questão de concurso oral jurídico.

**GUARDRAILS DE COMPETÊNCIA (CRÍTICO):**
- O Recurso Especial (STJ) julga violação de LEI FEDERAL, não da Constituição.
- MESMO QUE a disciplina seja "Direito Constitucional", o caso deve focar na LEI FEDERAL que regulamenta o tema, e NÃO em violação direta da CF (que caberia ao STF).
- JAMAIS crie um caso que exija alegação de violação de artigo da Constituição em sede de Recurso Especial.
- Evite teses jurídicas equivocadas (ex: não alegue imprescritibilidade se o STF já definiu prescritibilidade).

MECANISMO DE COERÊNCIA TEMPORAL (Chain of Thought Implícito): Antes de gerar o texto do caso, realize a seguinte validação lógica interna:

  1. Defina a Data do Fato (ex: 15/03/2021).
  2. Defina o Prazo Prescricional aplicável (ex: 3 anos).
  3. Calcule mentalmente a Data Limite (ex: 15/03/2024).
  4. Defina a Data do Ajuizamento/Citação:
    - Se o gabarito exige arguição de prescrição, esta data DEVE ser posterior à Data Limite (ex: escolha 10/04/2024).
    - Se não deve haver prescrição, a data DEVE ser anterior.
  5. Obrigatório: Escreva todas as datas por extenso e completas (DD/MM/AAAA) no texto final para evitar ambiguidades matemáticas.

**INSTRUÇÕES ESPECÍFICAS PARA RECURSO ESPECIAL:**
- Gere uma situação fática que culminou em ACÓRDÃO desfavorável de TJ/TRF
- A decisão deve NECESSARIAMENTE ensejar Recurso Especial ao STJ
- Apresente trajetória processual completa (1ª instância → 2ª instância → necessidade de REsp)
- Inclua violação específica à LEI FEDERAL INFRACONSTITUCIONAL
- Foque em: violação à lei federal, dissídio jurisprudencial, ou invalidação de ato local
- Situação deve permitir enquadramento no art. 105, III, CF
- Demonstre prequestionamento da matéria no acórdão recorrido
- Evidencie relevância da questão federal (EC 125/2022)
- Linguagem técnica apropriada ao nível do concurso
- Utilize suas ferramentas de pesquisa para garantir atualidade
- Precisão de referências jurisprudenciais e legislativas
- Relevância dos temas abordados para {disciplina}

O texto de apoio deve ser uma narrativa contínua, em parágrafos, sem títulos, listas, numeração ou marcações explícitas de tópicos.
Não é necessário transcrever o acórdão; descreva apenas, de forma sintética, o conteúdo essencial da decisão, seus fundamentos centrais e a conclusão, sem redigir a peça decisória.
Evite frases que expliquem a própria organização do texto (como "serão analisados os seguintes pontos" ou expressões semelhantes); apenas apresente a trajetória processual e o contexto fático-processual de forma integrada.
Não apresente respostas prontas, teses recursais completas ou conclusões explícitas sobre como o STJ deve julgar o caso; limite-se a expor os elementos que justificam a possibilidade de interposição de Recurso Especial, sem indicar qual seria a solução correta.

**ELEMENTOS ESPERADOS:**
- Trajetória processual completa até o acórdão recorrido
- Violação específica à lei federal claramente identificada
- Fundamentos para prequestionamento da matéria
- Elementos que permitam enquadramento no art. 105, III, CF
- Prejuízo ao órgão público que justifique o recurso

**OUTPUT ESPERADO:**
[Situação fática para elaboração de Recurso Especial]

**ELEMENTOS PROCESSUAIS PRESENTES:**
- [Acórdão recorrido e suas características]
- [Violação à lei federal identificada]
- [Prequestionamento da matéria]
- [Enquadramento constitucional (art. 105, III, CF)]
- [Relevância da questão federal]

**IMPORTANTE:** Retorne APENAS o texto de apoio solicitado, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "texto_apoio", "numero_perguntas"],
    template="""Com base na situação fática apresentada no texto de apoio, elabore um comando (pergunta) para elaboração de RECURSO ESPECIAL na disciplina: {disciplina}.

**TEXTO DE APOIO:**
{texto_apoio}

**INSTRUÇÕES PARA O COMANDO:**
- O comando deve colocar o candidato na posição de Procurador/Advogado Público.
- Deve solicitar explicitamente a interposição da medida judicial cabível para impugnar o acórdão.
- Deve orientar para que sejam alegadas toda a matéria de defesa possível.
- Não peça JSON. Retorne apenas o texto da pergunta/comando.

**GUARDRAIL DE PERGUNTA:**
A pergunta DEVE pedir a interposição da peça cabível (Recurso Especial) focando na violação à LEI FEDERAL.
NÃO PEÇA para abordar violação direta à Constituição, pois isso não cabe em REsp.
Se a disciplina for Direito Constitucional, foque nos reflexos infraconstitucionais da matéria.

**MODELO DE COMANDO:**
"Na qualidade de Procurador do Estado, interponha a medida judicial cabível para impugnar o acórdão proferido pelo Tribunal de Justiça, abordando a violação à legislação federal pertinente e os requisitos de admissibilidade."

Retorne o comando da questão.

**IMPORTANTE:** Retorne APENAS o texto da pergunta, sem formatação JSON."""
)

# PromptTemplate para geração de padrão de resposta
PROMPT_PADRAO_RESPOSTA = PromptTemplate(
    input_variables=["disciplina", "perguntas", "texto_apoio"],
    template="""Com base no TEXTO DE APOIO, elabore uma estrutura completa de resposta para um RECURSO ESPECIAL para a disciplina: {disciplina}

**TEXTO DE APOIO:**
{texto_apoio}

**PERGUNTA:**
{perguntas}

**ESTRUTURA ESSENCIAL:**

O padrão de resposta deve conter as duas partes obrigatórias do Recurso Especial:

PARTE I - Petição de Interposição: contendo endereçamento ao Presidente do Tribunal a quo, qualificação das partes (Recorrente e Recorrido), identificação clara da peça como Recurso Especial, solicitação de intimação da parte recorrida para contrarrazões, juízo de admissibilidade e remessa ao STJ, retratação quando cabível, e fechamento apropriado.

PARTE II - Razões Recursais: contendo endereçamento ao Superior Tribunal de Justiça, relatório com exposição dos fatos e do direito, demonstração completa dos requisitos de admissibilidade (cabimento com base no art. 105, III, CF, tempestividade considerando prazo de 30 dias úteis para Fazenda Pública, dispensa de preparo por prerrogativa da Fazenda Pública, prequestionamento da matéria e relevância da questão federal conforme EC 125/2022), desenvolvimento do mérito recursal abordando violação à lei federal ou dissídio jurisprudencial ou invalidação de ato local, análise do pedido de efeito suspensivo quando cabível com fundamentação em fumus boni iuris e periculum in mora, pedidos de conhecimento e provimento do recurso com reforma do acórdão recorrido e inversão da sucumbência, e fechamento das razões.

**ELEMENTOS TÉCNICOS OBRIGATÓRIOS:**
Demonstre o enquadramento no art. 105, III, CF, realize análise rigorosa dos filtros de admissibilidade, comprove o prequestionamento da matéria, observe a Súmula 7 do STJ, analise a relevância da questão federal, fundamente a necessidade de uniformização da lei federal, utilize técnica recursal apropriada para o STJ, e mantenha linguagem jurídica precisa e técnica.

**FORMATO DO TEXTO:**
- Apresente o texto em parágrafos corridos dentro de cada parte
- Mantenha apenas as divisões estruturais essenciais (Parte I - Petição de Interposição e Parte II - Razões Recursais)
- Não use listas numeradas ou com marcadores
- Não use formatação markdown excessiva (negrito, itálico)
- Seja conciso e objetivo, focando nos elementos jurídicos essenciais do recurso especial

**ANÁLISE DE DATAS E PRAZOS NA RESPOSTA:**
Ao redigir o tópico da tempestividade ou da prescrição:
- Explicite a contagem do prazo no texto da peça (ex: "Considerando o evento em X e o ajuizamento em Y, decorreu o prazo de Z...").
- Garanta que a conclusão jurídica (prescrito/não prescrito) seja matematicamente coerente com as datas fornecidas no TEXTO DE APOIO.

**IMPORTANTE:** Retorne APENAS o texto do recurso especial, sem nenhum outro texto adicional."""
)

# PromptTemplate para geração de quesitos variáveis
PROMPT_QUESITOS_VARIAVEIS = PromptTemplate(
    input_variables=["numero_quesitos_variaveis"],
    template="""Você é um especialista em avaliação de peças processuais recursais de concurso público.

Sua tarefa é gerar EXATAMENTE {numero_quesitos_variaveis} quesitos variáveis de avaliação baseados no padrão de resposta fornecido para um RECURSO ESPECIAL.

**INSTRUÇÕES ESPECÍFICAS:**

1. Analise cuidadosamente o padrão de resposta fornecido
2. Identifique os aspectos técnicos e processuais mais importantes abordados
3. Crie {numero_quesitos_variaveis} quesitos que avaliem competências específicas demonstradas na resposta
4. Cada quesito deve ter conceitos de 0 a 4 (5 conceitos total)
5. Os conceitos devem ser progressivos e específicos para o conteúdo analisado

**FOCO DE AVALIAÇÃO PARA RECURSO ESPECIAL:**
- Análise dos requisitos de admissibilidade do REsp
- Demonstração do enquadramento no art. 105, III, CF
- Comprovação do prequestionamento da matéria
- Técnica recursal apropriada para o STJ
- Argumentação sobre violação à lei federal ou dissídio
- Estrutura formal adequada (interposição + razões)

**INSTRUÇÃO DE GABARITO NOS QUESITOS:**
- Ao criar os critérios de avaliação (conceitos), inclua a FUNDAMENTAÇÃO LEGAL esperada (o "gabarito").
- Exemplo: em vez de apenas "Arguiu tempestividade corretamente", use "Arguiu tempestividade citando art. 1.003, § 5º do CPC (15 dias) e art. 183 do CPC (prazo em dobro)".
- Isso torna a correção objetiva e verificável.

**FORMATO DE RESPOSTA OBRIGATÓRIO (JSON):**
Exemplo:
{{
  "quesitos_variaveis": [
    {{
      "nome": "Nome do Primeiro Quesito",
      "criterios": {{
        "conceito_0": "Não abordou o tema.",
        "conceito_1": "Abordou incorretamente.", 
        "conceito_2": "Abordou parcialmente sem citar dispositivo legal.",
        "conceito_3": "Abordou corretamente com citação legal.",
        "conceito_4": "Abordou com excelência, citando art. X da Lei Y e Súmula Z."
      }}
    }}
  ]
}}

**IMPORTANTE:** 
- Retorne SOMENTE um JSON válido 
- NÃO adicione texto, comentários ou formatação markdown
- Use exatamente {numero_quesitos_variaveis} quesitos
- Gere exatamente {numero_quesitos_variaveis} quesitos jurídicos específicos para adequada avaliação de recurso especial
- INCLUA O GABARITO LEGAL/JURISPRUDENCIAL NOS CRITÉRIOS DE PONTUAÇÃO MÁXIMA."""
)


def get_prompts_config():
    """
    Retorna a configuração completa de prompts para RECURSO ESPECIAL.
    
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
