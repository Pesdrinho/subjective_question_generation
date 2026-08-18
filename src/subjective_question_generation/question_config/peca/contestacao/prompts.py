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
    input_variables=["disciplina", "contexto_pesquisa", "bloco_evidencia"],
    template="""
{bloco_evidencia}
Com base na disciplina de {disciplina}, você deve gerar uma situação onde o ente público
JÁ FOI PROCESSADO e precisa apresentar sua defesa para questão de concurso jurídico.

**CONTEXTO JURÍDICO RECUPERADO:**
{contexto_pesquisa}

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

ELEMENTOS OBRIGATÓRIOS PARA CONTESTAÇÃO:
O texto deve conter, de forma integrada na narrativa: processo já existente com dados processuais completos, petição inicial com vícios ou elementos impugnáveis, elementos para pelo menos uma preliminar (art. 337 CPC), questões de mérito para defesa específica, possibilidade de prejudiciais de mérito (prescrição, decadência) e aspectos procedimentais impugnáveis.

PRELIMINARES MAIS COMUNS:
O caso pode envolver inexistência ou nulidade da citação, incompetência do juízo, indevida concessão de gratuidade, ausência de legitimidade, inépcia da inicial, litispendência, coisa julgada, defeito de representação ou impugnação ao valor da causa.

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
Com base na situação fática apresentada no texto de apoio, elabore um comando (pergunta) para elaboração de CONTESTAÇÃO na disciplina: {disciplina}.

**CONTEXTO JURÍDICO ADICIONAL:**
{contexto_pesquisa}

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
- Citar jurisprudência dos tribunais superiores sobre o tema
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
- Não invente preliminares ou vícios não identificáveis.

2. CORREÇÃO JURÍDICA E COMPLETUDE:
- O prazo para a Fazenda Pública contestar é EM DOBRO (art. 183, CPC/2015)
- Cite artigos específicos (arts. 335, 337 CPC)
- Ao arguir prescrição, verifique as datas do caso

3. ESTILO PGE/AGU (conciso, objetivo, técnico):
- Linguagem institucional, impessoal e objetiva
- Priorize: dispositivos legais, precedentes aplicáveis
- Evite: texto prolixo, repetições, evasões

4. ESTRUTURA OBRIGATÓRIA DA CONTESTAÇÃO:
- Endereçamento ao juízo competente
- Qualificação das partes
- Tempestividade (prazo em dobro art. 183 CPC)
- Preliminares (art. 337 CPC) apenas as identificáveis
- Prejudiciais de mérito (prescrição, decadência) se aplicável
- Mérito: impugnação específica dos fatos e fundamentos
- Tutela provisória: impugnação se houver pedido na inicial
- Pedidos: acolhimento preliminares, mérito, sucumbência
- Fechamento

5. EXTENSÃO: 25 a 35 linhas no mérito. Seja completo mas objetivo.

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
