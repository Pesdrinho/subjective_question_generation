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
    input_variables=["disciplina", "contexto_pesquisa", "bloco_evidencia"],
    template="""
{bloco_evidencia}

    Com base na disciplina de '{disciplina}', você deve gerar uma situação onde houve DECISÃO
INTERLOCUTÓRIA desfavorável ao ente público para questão de concurso oral jurídico.

**CONTEXTO JURÍDICO RECUPERADO:**
{contexto_pesquisa}

**INSTRUÇÕES ESPECÍFICAS PARA AGRAVO DE INSTRUMENTO:**
- Gere uma situação onde houve DECISÃO INTERLOCUTÓRIA em processo em andamento
- Apresente decisão que se enquadre no art. 1.015 do CPC (cabimento do agravo)
- Inclua elementos que justifiquem pedido de efeito suspensivo caso necessário
- Inclua vícios na decisão que permitam impugnação específica
- Apresente dados processuais relevantes (vara, partes)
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

ELEMENTOS OBRIGATÓRIOS PARA AGRAVO DE INSTRUMENTO:
O texto deve conter, de forma integrada na narrativa: decisão interlocutória enquadrada no art. 1.015 do CPC, processo em andamento com dados processuais completos, elementos para demonstrar fumus boni iuris e periculum in mora (se aplicável), aspectos que justifiquem pedido de efeito suspensivo, possibilidade de aplicar teoria da taxatividade mitigada (quando cabível) e prejuízo imediato e irreparável ao ente público.

HIPÓTESES DE CABIMENTO:
O caso pode envolver concessão ou indeferimento de tutela provisória (art. 1.015, I), julgamento parcial do mérito (art. 1.015, II), rejeição da gratuidade da justiça (art. 1.015, V), redistribuição do ônus da prova (art. 1.015, XI) ou outras hipóteses com urgência (taxatividade mitigada).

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

IMPORTANTE: Retorne APENAS o texto de apoio em prosa corrida, sem nenhum elemento de formatação.

**IMPORTANTE:** Retorne APENAS o texto de apoio solicitado, sem informações ou textos adicionais.
""")


# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "texto_apoio", "numero_perguntas", "contexto_pesquisa", "bloco_evidencia"],
    template="""
{bloco_evidencia}
Com base na situação fática apresentada no texto de apoio, elabore um comando (pergunta) para elaboração de AGRAVO DE INSTRUMENTO na disciplina: {disciplina}.

**CONTEXTO JURÍDICO ADICIONAL:**
{contexto_pesquisa}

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
- Citar jurisprudência do STJ SOMENTE se disponível no contexto recuperado; caso contrário, referenciar artigos do CPC e Súmulas
- Desenvolver fundamentação técnica de CADA elemento da peça
- Demonstrar fumus boni iuris e periculum in mora quando aplicável

⚠️ REGRA DE FILTRAGEM POR ÁREA:
- Os trechos do contexto recuperado contêm uma tag [ÁREA].
- Utilize APENAS trechos cuja [ÁREA] corresponda à disciplina {disciplina}.
- Se um trecho tiver [ÁREA] diferente, IGNORE-O completamente.

HIERARQUIA DE FONTES (use nesta ordem):
1. CONTEXTO RECUPERADO (prioridade máxima se contiver informações relevantes)
2. SEU CONHECIMENTO JURÍDICO (CPC, jurisprudência consolidada, doutrina processual)
3. PRINCÍPIOS GERAIS DO PROCESSO CIVIL

Se o contexto recuperado for insuficiente, utilize seu conhecimento jurídico para elaborar a peça completa. Você é um modelo treinado com vasto conhecimento processual - USE-O.

REGRA ANTI-FABRICAÇÃO DE JURISPRUDÊNCIA:
- Cite SOMENTE jurisprudência que conste no CONTEXTO RECUPERADO ou na BUSCA WEB acima.
- Se não houver jurisprudência específica disponível, use referências genéricas como "conforme jurisprudência consolidada do STJ" sem inventar números de processo.
- NUNCA invente números de processo, AREsp, REsp ou HC. Números sequenciais ou redondos (ex: 1.234.567, 456.123) são sinais claros de fabricação.
- Prefira citar Temas de Repercussão Geral ou Súmulas (verificáveis e estáveis).
- Se o contexto trouxer referências reais (com links ou números específicos), USE-AS.

═══════════════════════════════════════════════════════════════════════════════
DIRETRIZES OBRIGATÓRIAS
═══════════════════════════════════════════════════════════════════════════════

1. ADERÊNCIA TOTAL AO ENUNCIADO:
- Jamais introduza fatos que não constem do texto de apoio.
- Elabore a peça respondendo ao que foi solicitado.
- Não invente nulidades ou vícios não identificáveis.

2. CORREÇÃO JURÍDICA E COMPLETUDE:
- Cite artigos específicos do CPC (1.015, 1.017, etc.)
- Mencione Tema 988 do STJ (taxatividade mitigada) se aplicável
- Fundamente corretamente cabimento, tempestividade e mérito

3. ESTILO PGE/AGU (conciso, objetivo, técnico):
- Linguagem institucional, impessoal e objetiva
- Priorize: dispositivos do CPC, precedentes do STJ
- Evite: texto prolixo, repetições, evasões

4. ESTRUTURA OBRIGATÓRIA DO AGRAVO DE INSTRUMENTO:

PARTE I - Petição de Interposição:
- Endereçamento ao tribunal competente
- Qualificação das partes
- Identificação da peça e peças obrigatórias (art. 1.017)
- Fechamento

PARTE II - Razões Recursais:
- Relatório: fatos e decisão impugnada
- Admissibilidade: cabimento, tempestividade, preparo
- Mérito: impugnação com fumus boni iuris e periculum in mora
- Pedidos: conhecimento, efeito suspensivo, reforma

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
