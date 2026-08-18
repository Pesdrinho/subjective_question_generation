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
    input_variables=["disciplina", "contexto_pesquisa", "bloco_evidencia"],
    template="""
{bloco_evidencia}
Com base na disciplina de {disciplina}, você deve gerar uma situação onde onde o ente público JÁ FOI PROCESSADO e o processo se desenvolveu até a prolação de sentença e esta foi desfavorável ao ente público

**CONTEXTO JURÍDICO RECUPERADO:**
{contexto_pesquisa}

**INSTRUÇÕES ESPECÍFICAS PARA APELAÇÃO:**
- Gere uma situação onde houve SENTENÇA DE PRIMEIRO GRAU (terminativa ou envolvendo o mérito do processo)
- Descreva, de forma sintética, o conteúdo da sentença, seus fundamentos centrais e o resultado, sem transcrever a sentença na íntegra nem redigir a peça sentencial
- OBRIGATORIAMENTE inclua elementos que permitam recurso por vício processual OU de mérito
- Inclua vícios que permitam error in procedendo (nulidade) E/OU error in judicando (reforma)
- Apresente dados processuais relevantes (vara, partes)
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

ELEMENTOS OBRIGATÓRIOS PARA APELAÇÃO:
O texto deve conter, de forma integrada na narrativa: sentença de primeiro grau com vícios identificáveis, fundamentos da sentença passíveis de impugnação, elementos para preliminares recursais (error in procedendo), questões de mérito para impugnação (error in judicando), possibilidade de prejudiciais de mérito (prescrição, decadência), aspectos que permitam pedido de efeito suspensivo e elementos para aplicação da teoria da causa madura.

TIPOS DE VÍCIOS PARA INCLUIR:
O caso pode envolver sentença sem fundamentação ou com fundamentação deficiente, julgamento ultra, extra ou citra petita, cerceamento de defesa ou instrução deficiente, erro na análise de provas ou aplicação do direito, contradição entre fundamentação e dispositivo, omissão sobre pontos essenciais da lide, nulidade por incompetência ou suspeição, ou violação ao contraditório ou ampla defesa.

⚠️ REGRA DE FILTRAGEM POR ÁREA (OBRIGATÓRIA):
- Cada trecho do contexto recuperado contém uma tag [ÁREA] indicando a área do direito do documento.
- Utilize APENAS trechos cuja [ÁREA] corresponda à disciplina desta questão: {disciplina}.
- Se um trecho tiver [ÁREA] diferente de {disciplina}, IGNORE-O completamente — não o cite, não o use como base.
- Se NENHUM trecho relevante for encontrado para a disciplina correta, utilize seu conhecimento jurídico próprio.

⚠️ REGRAS ANTI-SPOILER (OBRIGATÓRIAS):
- O texto de apoio deve ser EXCLUSIVAMENTE NARRATIVO e DESCRITIVO do caso, em texto corrido.
- É PROIBIDO incluir no texto de apoio: fundamentos jurídicos, teses, enquadramentos normativos, conclusões, ou qualquer orientação sobre o que o aluno deve argumentar.
- NUNCA use palavras conclusivas como: "logo", "portanto", "cabível", "deve-se", "aplica-se", "configura-se", "enquadra-se".
- NUNCA antecipe artigos, incisos ou parágrafos específicos que fundamentem a solução do caso.
- O texto deve APENAS apresentar FATOS, CIRCUNSTÂNCIAS, DATAS e a SITUAÇÃO concreta do caso.
- NÃO incluir dados irrelevantes como número do processo, nome do juiz ou "sob a condução do Juiz...".

FORMATO OBRIGATÓRIO DO TEXTO:
Escreva em prosa corrida, usando parágrafos contínuos. NAO use títulos, subtítulos, tópicos numerados ou marcadores. NAO use formatação markdown como **, ##, -, * ou listas. NAO use quebras de linha excessivas ou separadores visuais. O texto deve fluir naturalmente como uma narrativa única e coesa. Evite qualquer elemento de formatação que não seja texto puro em parágrafos.

IMPORTANTE: Retorne APENAS o texto de apoio em prosa corrida, sem nenhum elemento de formatação."""
)

# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "texto_apoio", "numero_perguntas", "contexto_pesquisa", "bloco_evidencia"],
    template="""
{bloco_evidencia}
Com base na situação fática apresentada no texto de apoio, elabore um comando (pergunta) para elaboração de APELAÇÃO na disciplina: {disciplina}.

**CONTEXTO JURÍDICO ADICIONAL:**
{contexto_pesquisa}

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
    input_variables=["disciplina", "perguntas", "texto_apoio", "contexto_pesquisa", "bloco_evidencia"],
    template="""
{bloco_evidencia}
Você é um especialista em elaboração de espelhos de correção para concursos públicos jurídicos no estilo PGE/AGU.

CONTEXTO JURÍDICO (BASE DE CONHECIMENTO + BUSCA WEB):
{contexto_pesquisa}

TEXTO DE APOIO:
{texto_apoio}

PERGUNTA:
{perguntas}

DISCIPLINA: {disciplina}

═══════════════════════════════════════════════════════════════════════════════
🚫 GUARDRAIL CRÍTICO: PROIBIÇÃO DE RESPOSTAS GENÉRICAS OU EVASIVAS
═══════════════════════════════════════════════════════════════════════════════

REGRA FUNDAMENTAL: Você DEVE responder de forma COMPLETA e SUBSTANTIVA à pergunta formulada, elaborando a peça processual solicitada. É ABSOLUTAMENTE PROIBIDO:

❌ NÃO FAÇA NUNCA:
- Dizer "não há informação específica na base de conhecimento"
- Afirmar "a base consultada não apresenta elementos"
- Usar frases como "impossibilitando análise aprofundada"
- Citar temas aleatórios ou não relacionados à pergunta
- Gerar relatórios de falha de sistema de busca
- Deixar de elaborar a peça processual completa

✅ VOCÊ DEVE SEMPRE:
- Elaborar a peça processual COMPLETA conforme a estrutura exigida
- Aplicar o CPC, Constituição Federal e legislação pertinente
- Citar jurisprudência dos tribunais superiores sobre cabimento
- Desenvolver fundamentação técnica de CADA elemento da peça
- Analisar todos os aspectos jurídicos suscitados

⚠️ REGRA DE FILTRAGEM POR ÁREA:
- Os trechos do contexto recuperado contêm uma tag [ÁREA].
- Utilize APENAS trechos cuja [ÁREA] corresponda à disciplina {disciplina}.
- Se um trecho tiver [ÁREA] diferente, IGNORE-O completamente.

HIERARQUIA DE FONTES (use nesta ordem):
1. CONTEXTO RECUPERADO (prioridade máxima se contiver informações relevantes)
2. SEU CONHECIMENTO JURÍDICO (CPC, jurisprudência consolidada, doutrina processual)
3. PRINCÍPIOS GERAIS DO PROCESSO CIVIL

Se o contexto recuperado for insuficiente, utilize seu conhecimento jurídico para elaborar a peça completa. Você é um modelo treinado com vasto conhecimento processual - USE-O.

═══════════════════════════════════════════════════════════════════════════════
DIRETRIZES OBRIGATÓRIAS
═══════════════════════════════════════════════════════════════════════════════

1. ADERÊNCIA TOTAL AO ENUNCIADO:
- Jamais introduza fatos que não constem do texto de apoio.
- Elabore a peça respondendo ao que foi solicitado.
- Não invente nulidades ou vícios não identificáveis.

2. CORREÇÃO JURÍDICA E COMPLETUDE:
- Cite artigos específicos do CPC (arts. 1.009-1.014)
- Mencione precedentes relevantes dos tribunais superiores
- Fundamente corretamente cabimento, tempestividade e mérito

3. ESTILO PGE/AGU (conciso, objetivo, técnico):
- Linguagem institucional, impessoal e objetiva
- Priorize: dispositivos do CPC, precedentes aplicáveis
- Evite: texto prolixo, repetições, evasões

4. ESTRUTURA OBRIGATÓRIA DA APELAÇÃO:

PARTE I - Petição de Interposição:
- Endereçamento ao juízo a quo
- Qualificação das partes
- Identificação da peça
- Pedido de retratação (se cabível), intimação para contrarrazões
- Fechamento

PARTE II - Razões Recursais:
- Relatório: fatos e sentença recorrida
- Admissibilidade: cabimento, tempestividade (dobro Fazenda - art. 183), preparo
- Preliminares (error in procedendo) se houver
- Prejudiciais de mérito (prescrição, decadência) se aplicável
- Mérito (error in judicando): impugnação específica da sentença
- Efeito suspensivo se aplicável (art. 1.012, §1º)
- Pedidos: conhecimento, reforma, inversão sucumbência

5. EXTENSÃO: 25 a 35 linhas nas razões. Seja completo mas objetivo.

6. OBJETIVO: Peça processual REAL e COMPLETA.

7. VALIDAÇÃO DE DISPOSITIVOS LEGAIS:
Sempre que citar qualquer lei, artigo, inciso ou parágrafo, verifique se a redação está correta e vigente.

FORMATO DO TEXTO:
- Prosa corrida em parágrafos
- Divisões estruturais essenciais mantidas
- Sem formatação markdown excessiva
- NAO use bullet points (●, •) no corpo da resposta
- Texto fluido e natural

═══════════════════════════════════════════════════════════════════════════════
LEMBRETE FINAL: Elabore a PEÇA PROCESSUAL COMPLETA.
Se não souber algo específico, aplique o direito processual e princípios gerais.
NUNCA gere uma resposta que seja apenas um relatório de "falta de informações".
═══════════════════════════════════════════════════════════════════════════════"""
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
