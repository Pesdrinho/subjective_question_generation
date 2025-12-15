"""
Configuração de prompts para CONTESTAÇÃO.

Este módulo define os PromptTemplates do Langchain para geração
de questões sobre contestação.
"""

from langchain_core.prompts import PromptTemplate

# Configurações
NUMERO_PERGUNTAS = 1
NUMERO_QUESITOS_VARIAVEIS = 8

# PromptTemplate para geração de texto de apoio
PROMPT_TEXTO_APOIO = PromptTemplate(
    input_variables=["disciplina"],
    template="""Com base na disciplina de {disciplina}, você deve gerar uma situação onde o ente público
JÁ FOI PROCESSADO e precisa apresentar sua defesa para questão de concurso jurídico.

**INSTRUÇÕES ESPECÍFICAS PARA CONTESTAÇÃO:**
- Gere uma situação onde o ente público JÁ FOI PROCESSADO e precisa apresentar defesa
- Narre um processo existente com dados processuais completos (vara, número, etc.)
- OBRIGATORIAMENTE inclua elementos que permitam alegar PELO MENOS UMA PRELIMINAR
- Permita alegar TODAS as teses de defesa cabíveis (processuais e de mérito)
- Foque em: defesa processual completa, impugnação específica, preliminares
- Situação deve permitir arguição de vícios processuais ou nulidades
- Utilize suas ferramentas de pesquisa para garantir atualidade
- Precisão de referências jurisprudenciais e legislativas
- Relevância dos temas abordados para {disciplina}

**GUARDRAILS DE DATAS E PRESCRIÇÃO (CRÍTICO):**
- Se for incluir a tese de PRESCRIÇÃO, as datas do caso DEVEM matematicamente sustentar essa alegação.
- Exemplo: Para prescrição quinquenal (Decreto 20.910/32), a data do fato deve ser anterior a 5 anos da data do ajuizamento/citação descrita.
- NÃO CRIE um caso onde a prescrição seja impossível matematicamente se a intenção for cobrá-la como tese de defesa.
- Defina datas coerentes (ex: fato em 2018, ajuizamento em 2024) se quiser viabilizar a prescrição.

**GUARDRAILS DE SEGURANÇA:**
- Garanta precisão técnica: evite inventar teses de defesa absurdas ou contrárias à lei expressa, a menos que haja base jurisprudencial.
- Se a disciplina for Direito Constitucional, as teses de defesa podem envolver constitucionalidade, mas a peça segue o rito do CPC.

MECANISMO DE COERÊNCIA TEMPORAL (Chain of Thought Implícito): Antes de gerar o texto do caso, realize a seguinte validação lógica interna:

  1. Defina a Data do Fato (ex: 15/03/2021).
  2. Defina o Prazo Prescricional aplicável (ex: 3 anos).
  3. Calcule mentalmente a Data Limite (ex: 15/03/2024).
  4. Defina a Data do Ajuizamento/Citação:
    - Se o gabarito exige arguição de prescrição, esta data DEVE ser posterior à Data Limite (ex: escolha 10/04/2024).
    - Se não deve haver prescrição, a data DEVE ser anterior.
  5. Obrigatório: Escreva todas as datas por extenso e completas (DD/MM/AAAA) no texto final para evitar ambiguidades matemáticas.

O texto de apoio deve ser uma narrativa contínua, em parágrafos, sem títulos, listas, numeração ou marcações explícitas de tópicos.
Evite frases que expliquem a própria organização do texto (como "serão analisados os seguintes pontos" ou expressões semelhantes); apenas descreva o processo e o contexto fático-processual de forma integrada.
Não apresente respostas prontas, teses defensivas completas ou conclusões explícitas sobre o que deve ser acolhido ou rejeitado; limite-se a expor os fatos e elementos processuais que permitam futuras perguntas, sem sugerir qual seria a solução correta.

**ELEMENTOS OBRIGATÓRIOS PARA CONTESTAÇÃO:**
- Processo já existente com dados processuais completos
- Petição inicial com vícios ou elementos impugnáveis
- Elementos para pelo menos uma preliminar (art. 337 CPC)
- Questões de mérito para defesa específica
- Possibilidade de prejudiciais de mérito (prescrição, decadência)
- Aspectos procedimentais impugnáveis

**PRELIMINARES MAIS COMUNS PARA INCLUIR:**
- Inexistência ou nulidade da citação da Fazenda Pública
- Incompetência absoluta ou relativa do juízo
- Indevida concessão do benefício de gratuidade de justiça
- Ausência de legitimidade ativa ou passiva
- Inépcia da inicial (falta de pedido, causa de pedir)
- Litispendência ou coisa julgada
- Defeito de representação processual
- Impugnação ao valor da causa

**EXEMPLOS DE SITUAÇÕES PARA CONTESTAÇÃO:**
- Ações coletivas contra entes públicos
- Processos trabalhistas com responsabilidade subsidiária
- Ações de cobrança ou indenização
- Mandados de segurança contra atos administrativos
- Ações previdenciárias contra INSS
- Ações civis públicas por danos ambientais
- Processos administrativos disciplinares

**OUTPUT ESPERADO:**
[Situação fática detalhada de processo existente onde o ente público foi processado]

**ELEMENTOS PROCESSUAIS PRESENTES:**
- [Dados do processo existente]
- [Preliminares cabíveis identificadas]
- [Vícios processuais ou nulidades]
- [Questões de prescrição ou decadência]
- [Pontos de defesa de mérito]


**IMPORTANTE:** Retorne APENAS o texto de apoio solicitado, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "texto_apoio", "numero_perguntas"],
    template="""Com base na situação fática apresentada no texto de apoio, elabore um comando (pergunta) para elaboração de CONTESTAÇÃO na disciplina: {disciplina}.

**TEXTO DE APOIO:**
{texto_apoio}

**INSTRUÇÕES PARA O COMANDO:**
- O comando deve colocar o candidato na posição de Procurador/Advogado Público.
- Deve solicitar explicitamente a defesa dos interesses do ente público.
- Deve orientar para que sejam alegadas toda a matéria de defesa possível (preliminares e mérito).
- Não peça JSON. Retorne apenas o texto da pergunta/comando.

**MODELO DE COMANDO:**
"Na qualidade de Procurador do Município, redija a peça processual cabível para defesa dos interesses do ente público, alegando toda a matéria de defesa pertinente, processual e de mérito."

MECANISMO DE COERÊNCIA TEMPORAL (Chain of Thought Implícito): Antes de gerar o texto do caso, realize a seguinte validação lógica interna:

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
- Não invente preliminares ou vícios não identificáveis no caso.

2. CORREÇÃO JURÍDICA E REALISMO:
- Utilize apenas fundamentos que existam na jurisprudência real e no texto legal.
- Nunca afirme jurisprudência inexistente.
- O prazo para a Fazenda Pública contestar é EM DOBRO (art. 183, CPC/2015).
- Ao arguir PRESCRIÇÃO, verifique se as datas do caso permitem a tese.

3. ESTILO PGE/AGU (conciso, objetivo, sem doutrina excessiva):
- Linguagem institucional, impessoal e objetiva.
- Uso MÍNIMO de doutrina (apenas quando absolutamente necessário).
- Priorize: dispositivos do CPC, princípios processuais, precedentes dos tribunais superiores.
- Evite: texto prolixo, parágrafos longos, repetições, citações doutrinárias ornamentais.

4. ESTRUTURA OBRIGATÓRIA DA CONTESTAÇÃO:
(1) Endereçamento: ao juízo competente.
(2) Qualificação: das partes (contestante e contestado).
(3) Tempestividade: análise do prazo em dobro (art. 183, CPC).
(4) Preliminares (art. 337, CPC): apenas as identificáveis no caso (incompetência, ilegitimidade, inépcia, etc.).
(5) Prejudiciais de mérito: prescrição, decadência (se as datas do caso permitirem).
(6) Mérito: impugnação específica dos fatos e fundamentos da inicial (ônus da impugnação específica).
(7) Tutela provisória: se houver pedido na inicial, impugnar demonstrando ausência de fumus boni iuris ou periculum in mora.
(8) Pedidos: acolhimento das preliminares, reconhecimento da prescrição/decadência, improcedência dos pedidos.
(9) Fechamento.

5. EXTENSÃO:
- Produza resposta com 20 a 30 linhas no mérito.
- Evite excesso de detalhamento.

6. OBJETIVO:
- O texto final deve parecer um ESPELHO DE CORREÇÃO OFICIAL DE BANCA, não um artigo acadêmico.

**ANÁLISE DE DATAS E PRAZOS:**
- Explicite a contagem do prazo no texto (ex: "Considerando o evento em X e o ajuizamento em Y...").
- Garanta coerência matemática com as datas do TEXTO DE APOIO.

**FORMATO DO TEXTO:**
- Apresente o texto em parágrafos corridos.
- Mantenha as divisões estruturais essenciais da contestação.
- Não use listas numeradas ou com marcadores no corpo da peça.
- Não use formatação markdown excessiva.

**IMPORTANTE:** Retorne APENAS o texto da contestação, sem nenhum outro texto adicional."""
)

# PromptTemplate para geração de quesitos variáveis
PROMPT_QUESITOS_VARIAVEIS = PromptTemplate(
    input_variables=["numero_quesitos_variaveis"],
    template="""Você é um especialista em avaliação de questões jurídicas de concurso público.

Sua tarefa é gerar EXATAMENTE {numero_quesitos_variaveis} quesitos variáveis de avaliação baseados no padrão de resposta fornecido para uma CONTESTAÇÃO.

**INSTRUÇÕES ESPECÍFICAS:**

1. Analise cuidadosamente o padrão de resposta fornecido
2. Identifique os aspectos jurídicos e técnicos específicos da contestação
3. Crie {numero_quesitos_variaveis} quesitos que avaliem competências jurídicas específicas demonstradas
4. Cada quesito deve ter conceitos de 0 a 4 (5 conceitos total)
5. Os conceitos devem ser progressivos e específicos para o conteúdo analisado

**FOCO DE AVALIAÇÃO PARA CONTESTAÇÕES:**
- Estratégia defensiva e timing processual adequado
- Análise técnica de preliminares processuais
- Formulação técnica de defesas de mérito
- Análise e fundamentação de reconvenção
- Técnica de contestação e capacidade argumentativa defensiva
- Domínio de procedimento e pressupostos processuais
- Integração entre direito material e processual
- Qualidade técnica da fundamentação jurídica

**INSTRUÇÃO DE GABARITO NOS QUESITOS:**
- Ao criar os critérios de avaliação (conceitos), inclua a FUNDAMENTAÇÃO LEGAL esperada (o "gabarito").
- Exemplo: em vez de apenas "Alegou prescrição corretamente", use "Alegou prescrição com base no art. 1º do Decreto 20.910/32".
- Isso torna a correção objetiva e verificável.

**OBSERVAÇÃO GERAL:**
pode ser que a parte peça, em sua inicial, a tutela provisória (fundada na urgência ou na evidência. O mais comum é a de urgência). nesse caso, após o mérito, a parte terá que impugnar esse pedido. basicamente, demonstrar que não existe, no caso narrado, fumus boni iuris e/ou periculum in  mora

  **FORMATO DE RESPOSTA OBRIGATÓRIO (JSON):**
Exemplo:
{{
  "quesitos_especificos": [
    {{
      "quesito_variavel": "Nome do Primeiro Quesito",
      "criterios": {{
        "conceito_0": "Não abordou o tema.",
        "conceito_1": "Abordou de forma incorreta.", 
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
- Gere exatamente {numero_quesitos_variaveis} quesitos jurídicos específicos para avaliação de contestações
- INCLUA O GABARITO LEGAL/JURISPRUDENCIAL NOS CRITÉRIOS DE PONTUAÇÃO MÁXIMA."""
)


def get_prompts_config():
    """
    Retorna a configuração completa de prompts para CONTESTAÇÃO.
    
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
