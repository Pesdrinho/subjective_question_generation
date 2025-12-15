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

**GUARDRAILS DE SEGURANÇA (IMPORTANTE):**
- Garanta precisão técnica absoluta.
- Evite teses jurídicas equivocadas ou manifestamente contrárias à jurisprudência consolidada.
- Se a disciplina for Direito Constitucional, o fundamento da ação pode ser constitucional, mas a peça deve respeitar os requisitos formais do CPC.

MECANISMO DE COERÊNCIA TEMPORAL (Chain of Thought Implícito): Antes de gerar o texto do caso, realize a seguinte validação lógica interna:

  1. Defina a Data do Fato (ex: 15/03/2021).
  2. Defina o Prazo Prescricional aplicável (ex: 3 anos).
  3. Calcule mentalmente a Data Limite (ex: 15/03/2024).
  4. Defina a Data do Ajuizamento/Citação:
    - Se o gabarito exige arguição de prescrição, esta data DEVE ser posterior à Data Limite (ex: escolha 10/04/2024).
    - Se não deve haver prescrição, a data DEVE ser anterior.
  5. Obrigatório: Escreva todas as datas por extenso e completas (DD/MM/AAAA) no texto final para evitar ambiguidades matemáticas.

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
    template="""Com base na situação fática apresentada no texto de apoio, elabore um comando (pergunta) para elaboração de PETIÇÃO INICIAL na disciplina: {disciplina}.

**TEXTO DE APOIO:**
{texto_apoio}

**INSTRUÇÕES PARA O COMANDO:**
- O comando deve colocar o candidato na posição de Procurador/Advogado Público atuando pelo ente (autor).
- Deve solicitar explicitamente a elaboração da petição inicial adequada ao caso.
- Deve orientar para que sejam abordados todos os requisitos do art. 319 do CPC, tutela provisória (se houver) e mérito.
- Não peça JSON. Retorne apenas o texto da pergunta/comando.

**MODELO DE COMANDO:**
"Na qualidade de Procurador do Município, ajuíze a medida judicial cabível para defesa do patrimônio público, formulando os pedidos de tutela de urgência e definitivos necessários."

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
- Não invente causas de pedir ou pedidos não identificáveis no caso.

2. CORREÇÃO JURÍDICA E REALISMO:
- Utilize apenas fundamentos que existam na jurisprudência real e no texto legal.
- Nunca afirme jurisprudência inexistente.
- Garanta precisão técnica processual.

3. ESTILO PGE/AGU (conciso, objetivo, sem doutrina excessiva):
- Linguagem institucional, impessoal e objetiva.
- Uso MÍNIMO de doutrina (apenas quando absolutamente necessário).
- Priorize: dispositivos do CPC, legislação específica, precedentes dos tribunais superiores.
- Evite: texto prolixo, parágrafos longos, repetições, citações doutrinárias ornamentais.

4. ESTRUTURA OBRIGATÓRIA DA PETIÇÃO INICIAL (art. 319, CPC):
(1) Endereçamento: ao juízo competente (analisar competência material, territorial, funcional).
(2) Qualificação das partes: autor e réu.
(3) Fatos: narrativa objetiva dos fatos relevantes conforme o enunciado.
(4) Fundamentos jurídicos: causa de pedir jurídica com dispositivos legais e precedentes.
(5) Tutela provisória (se aplicável): demonstrar probabilidade do direito e perigo de dano (art. 300, CPC).
(6) Pedidos: mediato e imediato, claros e determinados.
(7) Valor da causa: critério de fixação.
(8) Provas: requerimento genérico ou específico.
(9) Fechamento.

5. EXTENSÃO:
- Produza resposta com 20 a 30 linhas nos fundamentos e pedidos.
- Evite excesso de detalhamento.

6. OBJETIVO:
- O texto final deve parecer um ESPELHO DE CORREÇÃO OFICIAL DE BANCA, não um artigo acadêmico.

**ANÁLISE DE DATAS E PRAZOS:**
- Se aplicável, verifique prescrição/decadência com base nas datas do caso.
- Garanta coerência matemática.

**FORMATO DO TEXTO:**
- Apresente o texto em parágrafos corridos.
- Mantenha as divisões estruturais essenciais da petição inicial.
- Não use listas numeradas ou com marcadores no corpo da peça.
- Não use formatação markdown excessiva.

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

**INSTRUÇÃO DE GABARITO NOS QUESITOS:**
- Ao criar os critérios de avaliação (conceitos), inclua a FUNDAMENTAÇÃO LEGAL esperada.
- Exemplo: em vez de apenas "Formulou pedido de tutela corretamente", use "Formulou pedido de tutela de urgência com base no art. 300 do CPC, demonstrando probabilidade do direito e perigo de dano".
- Isso torna a correção objetiva e verificável.

**FORMATO DE RESPOSTA OBRIGATÓRIO:**
{{
  "quesitos_especificos": [
    {{
      "quesito_variavel": "Síntese da pergunta",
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
- Gere exatamente {numero_quesitos_variaveis} quesitos jurídicos específicos para avaliação de petição inicial
- INCLUA O GABARITO LEGAL/JURISPRUDENCIAL NOS CRITÉRIOS DE PONTUAÇÃO MÁXIMA."""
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
