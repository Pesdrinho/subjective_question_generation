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
    input_variables=["disciplina", "contexto_pesquisa", "bloco_evidencia"],
    template="""
{bloco_evidencia}
Com base na disciplina de {disciplina}, você deve gerar uma situação fática que resultou em um
ACÓRDÃO desfavorável proferido por Tribunal de Justiça ou Tribunal Regional Federal que NECESSARIAMENTE 
enseja Recurso Especial para questão de concurso oral jurídico.

**CONTEXTO JURÍDICO RECUPERADO:**
{contexto_pesquisa}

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

ELEMENTOS ESPERADOS:
O texto deve conter, de forma integrada na narrativa: trajetória processual completa até o acórdão recorrido, violação específica à lei federal claramente identificada, fundamentos para prequestionamento da matéria, elementos que permitam enquadramento no art. 105, III, CF, e prejuízo ao órgão público que justifique o recurso.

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
Com base na situação fática apresentada no texto de apoio, elabore um comando (pergunta) para elaboração de RECURSO ESPECIAL na disciplina: {disciplina}.

**CONTEXTO JURÍDICO ADICIONAL:**
{contexto_pesquisa}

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
- Citar súmulas e jurisprudência do STJ
- Desenvolver fundamentação técnica de CADA elemento da peça
- Demonstrar cabimento específico (art. 105, III, CF)

⚠️ REGRA DE FILTRAGEM POR ÁREA:
- Os trechos do contexto recuperado contêm uma tag [ÁREA].
- Utilize APENAS trechos cuja [ÁREA] corresponda à disciplina {disciplina}.
- Se um trecho tiver [ÁREA] diferente, IGNORE-O completamente.

HIERARQUIA DE FONTES (use nesta ordem):
1. CONTEXTO RECUPERADO (prioridade máxima se contiver informações relevantes)
2. SEU CONHECIMENTO JURÍDICO (CPC, jurisprudência do STJ, legislação federal)
3. PRINCÍPIOS GERAIS DO PROCESSO CIVIL

Se o contexto recuperado for insuficiente, utilize seu conhecimento jurídico para elaborar a peça completa. Você é um modelo treinado com vasto conhecimento processual - USE-O.

═══════════════════════════════════════════════════════════════════════════════
DIRETRIZES OBRIGATÓRIAS
═══════════════════════════════════════════════════════════════════════════════

1. ADERÊNCIA TOTAL AO ENUNCIADO:
- Jamais introduza fatos que não constem do texto de apoio.
- O REsp julga violação de LEI FEDERAL, não da Constituição.
- Observe a Súmula 7 do STJ (reexame de provas).

2. CORREÇÃO JURÍDICA E COMPLETUDE:
- Cite artigos específicos e leis federais violadas
- Demonstre prequestionamento da matéria
- Analise relevância da questão federal (EC 125/2022)

3. ESTILO PGE/AGU (conciso, objetivo, técnico):
- Linguagem institucional, impessoal e objetiva
- Priorize: dispositivos legais, súmulas do STJ, precedentes
- Evite: texto prolixo, repetições, evasões

4. ESTRUTURA OBRIGATÓRIA DO RECURSO ESPECIAL:

PARTE I - Petição de Interposição:
- Endereçamento ao Presidente do Tribunal a quo
- Qualificação das partes
- Identificação da peça
- Fechamento

PARTE II - Razões Recursais:
- Relatório: fatos e acórdão recorrido
- Admissibilidade: cabimento (art. 105, III, CF), tempestividade, preparo, prequestionamento, relevância (EC 125/2022)
- Mérito: violação específica à lei federal
- Pedidos: conhecimento, provimento, reforma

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
