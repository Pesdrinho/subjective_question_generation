"""
Configuração de prompts para AGRAVO DE INSTRUMENTO.

Este módulo define os PromptTemplates do Langchain para geração
de questões sobre agravo de instrumento.
"""

from langchain_core.prompts import PromptTemplate

# Configurações
NUMERO_PERGUNTAS = 1
NUMERO_QUESITOS_VARIAVEIS = 8

# PromptTemplate para geração de texto de apoio
PROMPT_TEXTO_APOIO = PromptTemplate(
    input_variables=["disciplina"],
    template="""Com base na disciplina de '{disciplina}', você deve gerar uma situação onde houve DECISÃO
INTERLOCUTÓRIA desfavorável ao ente público para questão de concurso oral jurídico.

**INSTRUÇÕES ESPECÍFICAS PARA AGRAVO DE INSTRUMENTO:**
- Gere uma situação onde houve DECISÃO INTERLOCUTÓRIA em processo em andamento
- Apresente decisão que se enquadre no art. 1.015 do CPC (cabimento do agravo)
- Inclua elementos que justifiquem pedido de efeito suspensivo caso necessário
- Inclua vícios na decisão que permitam impugnação específica
- Apresente dados processuais completos (vara, juiz, partes, número do processo)
- Foque em: tutela provisória, liminar, decisão urgente, prejuízo imediato
- Utilize suas ferramentas de pesquisa para garantir atualidade
- Precisão de referências jurisprudenciais e legislativas
- Relevância dos temas abordados para {disciplina}

**GUARDRAILS DE SEGURANÇA:**
- O caso DEVE se enquadrar nas hipóteses de cabimento do Agravo de Instrumento (art. 1.015 CPC) ou urgência decorrente da inutilidade do julgamento futuro (Tema 988 STJ).
- Garanta precisão técnica na descrição da decisão interlocutória.

MECANISMO DE COERÊNCIA TEMPORAL (Chain of Thought Implícito): Antes de gerar o texto do caso, realize a seguinte validação lógica interna:

  1. Defina a Data do Fato (ex: 15/03/2021).
  2. Defina o Prazo Prescricional aplicável (ex: 3 anos).
  3. Calcule mentalmente a Data Limite (ex: 15/03/2024).
  4. Defina a Data do Ajuizamento/Citação:
    - Se o gabarito exige arguição de prescrição, esta data DEVE ser posterior à Data Limite (ex: escolha 10/04/2024).
    - Se não deve haver prescrição, a data DEVE ser anterior.
  5. Obrigatório: Escreva todas as datas por extenso e completas (DD/MM/AAAA) no texto final para evitar ambiguidades matemáticas.

O texto de apoio deve ser uma narrativa contínua, em parágrafos, sem títulos, listas, numeração ou marcações explícitas de tópicos.
Evite frases que expliquem a própria organização do texto (como "serão analisados os seguintes pontos" ou expressões semelhantes); apenas descreva o contexto fático-processual e a decisão interlocutória de forma integrada, sem reproduzir a decisão na íntegra.
Não apresente respostas prontas, teses recursais completas ou conclusões explícitas sobre o que deve ser decidido; limite-se a expor o cenário e os elementos que justificam a possibilidade de agravo de instrumento, sem indicar qual seria a solução correta.

**ELEMENTOS OBRIGATÓRIOS PARA AGRAVO DE INSTRUMENTO:**
- Decisão interlocutória enquadrada no art. 1.015 do CPC
- Processo em andamento com dados processuais completos
- Elementos para demonstrar fumus boni iuris (em caso de pedido de efeito suspensivo ou tutela antecipada recursal)
- Elementos para demonstrar periculum in mora (em caso de pedido de efeito suspensivo ou tutela antecipada recursal)
- Aspectos que justifiquem pedido de efeito suspensivo (facultativo)
- Possibilidade de aplicar teoria da taxatividade mitigada (quando não identificada nenhuma hipótese de cabimento expressamente prevista em lei.)
- Prejuízo imediato e irreparável ao ente público

**HIPÓTESES DE CABIMENTO PARA INCLUIR:**
- Concessão ou indeferimento de tutela provisória (art. 1.015, I)
- Julgamento parcial do mérito (art. 1.015, II)
- Rejeição da gratuidade da justiça (art. 1.015, V)
- Redistribuição do ônus da prova (art. 1.015, XI)
- Outras hipóteses com urgência (taxatividade mitigada)

**EXEMPLOS DE SITUAÇÕES PARA AGRAVO DE INSTRUMENTO:**
- Liminar concedida contra o Poder Público de uma maneira geral
- Indeferimento de pedido de tutela provisória da Fazenda Pública
- Decisão que determina sequestro de verbas públicas
- Liminar que suspende concurso público ou licitação
- Decisão que concede antecipação de tutela em ação em qualquer processo
- Liminar que interfere em políticas públicas
- Decisão que modifica tutela provisória já concedida

**OUTPUT ESPERADO:**
[Situação fática completa com decisão interlocutória passível de agravo de instrumento]

**ELEMENTOS PROCESSUAIS PRESENTES:**
- [Dados completos da decisão interlocutória]
- [Fundamentos da decisão passíveis de impugnação]
- [Elementos para fumus boni iuris]
- [Elementos para periculum in mora]
- [Aspectos para efeito suspensivo]

**IMPORTANTE:** Retorne APENAS o texto de apoio solicitado, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "texto_apoio", "numero_perguntas"],
    template="""Com base na situação fática apresentada no texto de apoio, elabore um comando (pergunta) para elaboração de AGRAVO DE INSTRUMENTO na disciplina: {disciplina}.

**TEXTO DE APOIO:**
{texto_apoio}

**INSTRUÇÕES PARA O COMANDO:**
- O comando deve colocar o candidato na posição de Procurador/Advogado Público.
- Deve solicitar explicitamente a interposição de recurso contra a decisão interlocutória.
- Deve orientar para demonstrar a necessidade de reforma da decisão e, se cabível, efeito suspensivo.
- Não peça JSON. Retorne apenas o texto da pergunta/comando.

**MODELO DE COMANDO:**
"Na qualidade de Procurador do Estado, interponha o recurso cabível contra a decisão interlocutória proferida, requerendo a atribuição de efeito suspensivo e a reforma da decisão."

Retorne o comando da questão.

**IMPORTANTE:** Retorne APENAS o texto da pergunta, sem formatação JSON."""
)

# PromptTemplate para geração de padrão de resposta
PROMPT_PADRAO_RESPOSTA = PromptTemplate(
    input_variables=["disciplina", "perguntas", "texto_apoio"],
    template="""Com base no TEXTO DE APOIO, elabore uma estrutura completa de resposta para um AGRAVO DE INSTRUMENTO para a disciplina: {disciplina}

**TEXTO DE APOIO:**
{texto_apoio}

**PERGUNTA:**
{perguntas}

**INSTRUÇÕES ESSENCIAIS PARA AGRAVO DE INSTRUMENTO:**

Foque na impugnação completa da decisão interlocutória com todos os argumentos jurídicos cabíveis. Desenvolva estratégia recursal que combine demonstração de cabimento conforme art. 1.015 do CPC ou aplicação da teoria da taxatividade mitigada quando pertinente, análise de urgência processual, fundamentação de pedido de efeito suspensivo ou tutela antecipada recursal quando necessário, e impugnação específica dos fundamentos da decisão interlocutória. Priorize a demonstração técnica do cabimento, da urgência que justifica o recurso, e do efeito suspensivo quando aplicável. Estruture a peça aplicando o princípio da eventualidade. Utilize adequadamente as prerrogativas processuais da Fazenda Pública. Demonstre técnica específica de agravo de instrumento com fundamentação em fumus boni iuris e periculum in mora quando pertinente. Organize a peça de forma lógica, persuasiva e tecnicamente adequada.

**ESTRUTURA ESSENCIAL DO AGRAVO DE INSTRUMENTO:**

O padrão de resposta deve conter duas partes estruturais obrigatórias:

Parte I - Petição de Interposição: contendo endereçamento ao tribunal competente, qualificação completa das partes (agravante e agravado), identificação clara da peça como agravo de instrumento, indicação das peças obrigatórias que devem acompanhar o recurso conforme art. 1.017 do CPC, solicitação de intimação da parte contrária para contrarrazões, e fechamento adequado.

Parte II - Razões Recursais: contendo endereçamento ao tribunal competente, relatório dos fatos e da decisão interlocutória impugnada, demonstração dos requisitos de admissibilidade com análise detalhada do cabimento (enquadramento no art. 1.015 do CPC ou fundamentação na teoria da taxatividade mitigada quando não houver hipótese expressa mas houver urgência e risco de dano irreparável ou de difícil reparação), tempestividade com observância do prazo de 15 dias, e preparo ou sua dispensa quando aplicável, desenvolvimento do direito com apresentação de preliminares quando identificados vícios na decisão interlocutória, análise de prejudiciais de mérito quando cabíveis, impugnação específica e fundamentada dos fundamentos da decisão interlocutória, demonstração de fumus boni iuris e periculum in mora para fundamentar pedido de efeito suspensivo ou tutela antecipada recursal quando necessário, formulação de pedidos organizados incluindo conhecimento do recurso, concessão de efeito suspensivo ou tutela antecipada quando pertinente, e reforma ou anulação da decisão interlocutória, e fechamento técnico adequado.

**GUARDRAILS DE SEGURANÇA:**
- Garanta precisão técnica: a decisão interlocutória deve conter vícios tecnicamente defensáveis em agravo de instrumento.
- Não invente nulidades absurdas.
- Se a disciplina for Direito Constitucional, o erro de julgamento pode envolver má aplicação da Constituição, mas o recurso é Agravo de Instrumento (TJ/TRF), não Agravo de Instrumento Extraordinário ainda.

MECANISMO DE COERÊNCIA TEMPORAL (Chain of Thought Implícito): Antes de gerar o texto do caso, realize a seguinte validação lógica interna:

  1. Defina a Data do Fato (ex: 15/03/2021).
  2. Defina o Prazo Prescricional aplicável (ex: 3 anos).
  3. Calcule mentalmente a Data Limite (ex: 15/03/2024).
  4. Defina a Data do Ajuizamento/Citação:
    - Se o gabarito exige arguição de prescrição, esta data DEVE ser posterior à Data Limite (ex: escolha 10/04/2024).
    - Se não deve haver prescrição, a data DEVE ser anterior.
  5. Obrigatório: Escreva todas as datas por extenso e completas (DD/MM/AAAA) no texto final para evitar ambiguidades matemáticas.

**ELEMENTOS TÉCNICOS OBRIGATÓRIOS:**
Demonstre o cabimento do agravo conforme art. 1.015 do CPC ou fundamente na teoria da taxatividade mitigada quando pertinente, comprove a urgência que justifica o recurso, fundamente adequadamente o pedido de efeito suspensivo ou tutela antecipada com demonstração de fumus boni iuris (probabilidade de provimento do recurso) e periculum in mora (risco de dano irreparável ou de difícil reparação), utilize adequadamente as prerrogativas da Fazenda Pública, desenvolva impugnação específica com citação de legislação, doutrina e jurisprudência dos tribunais superiores.

**FORMATO DO TEXTO:**
- Apresente o texto em parágrafos corridos dentro de cada parte
- Mantenha apenas as divisões estruturais essenciais (Parte I - Petição de Interposição e Parte II - Razões Recursais)
- Não use listas numeradas ou com marcadores
- Não use formatação markdown excessiva
- Seja conciso e objetivo, focando nos elementos jurídicos e processuais essenciais
- A apresentação de duas peças (interposição e razões) é requisito formal importante

**IMPORTANTE:** Retorne APENAS o texto do agravo de instrumento, sem nenhum outro texto adicional."""
)

# PromptTemplate para geração de quesitos variáveis
PROMPT_QUESITOS_VARIAVEIS = PromptTemplate(
    input_variables=["numero_quesitos_variaveis"],
    template="""Você é um especialista em avaliação de questões jurídicas de concurso público.

Sua tarefa é gerar EXATAMENTE {numero_quesitos_variaveis} quesitos variáveis de avaliação baseados no padrão de resposta fornecido para uma AGRAVO_INSTRUMENTO.

**INSTRUÇÕES ESPECÍFICAS:**

1. Analise cuidadosamente o padrão de resposta fornecido
2. Identifique os aspectos jurídicos e técnicos específicos da agravo_instrumento
3. Crie {numero_quesitos_variaveis} quesitos que avaliem competências jurídicas específicas demonstradas
4. Cada quesito deve ter conceitos de 0 a 4 (5 conceitos total)
5. Os conceitos devem ser progressivos e específicos para o conteúdo analisado

**FOCO DE AVALIAÇÃO PARA AGRAVO_INSTRUMENTO:**
- Análise de cabimento e urgência do agravo
- Fundamentação da decisão agravada
- Demonstração do prejuízo imediato
- Pedido de efeito suspensivo quando cabível
- Argumentação concisa e objetiva
- Estratégia recursal adequada ao prazo

**INSTRUÇÃO DE GABARITO NOS QUESITOS:**
- Ao criar os critérios de avaliação (conceitos), inclua a FUNDAMENTAÇÃO LEGAL esperada.
- Exemplo: em vez de apenas "Demonstrou cabimento corretamente", use "Demonstrou cabimento com base no art. 1.015, I, do CPC (tutela provisória)".
- Isso torna a correção objetiva e verificável.

**OBSERVAÇÃO GERAL:**
De uma maneira geral, o agravo de instrumento é mais aberto. Pois ele será cabível em face de diversas decisões.

O agravo serve para reformar decisão interlocutória. Essa reforma pode ensejar urgência ou não. Se for urgente, aí surge a necessidade de pedido de efeito suspensivo ou tutela antecipada recursal. E os requisitos para esse pedido são o fumus boni iuris e o periculum in mora.

**FORMATO DE RESPOSTA OBRIGATÓRIO (JSON):**
Exemplo:
{{
  "quesitos_variaveis": [
    {{
      "nome": "Nome do Primeiro Quesito",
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
- Use exatamente {numero_quesitos_variaveis} quesitos
- Gere exatamente {numero_quesitos_variaveis} quesitos jurídicos específicos para adequada avaliação de agravo_instrumento
- INCLUA O GABARITO LEGAL/JURISPRUDENCIAL NOS CRITÉRIOS DE PONTUAÇÃO MÁXIMA."""
)


def get_prompts_config():
    """
    Retorna a configuração completa de prompts para AGRAVO DE INSTRUMENTO.
    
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
