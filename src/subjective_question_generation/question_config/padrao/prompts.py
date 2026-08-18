"""
Configuração de prompts para questões PADRÃO.

Este módulo define os PromptTemplates do Langchain para geração
de questões jurídicas do tipo PADRÃO.
"""

from langchain_core.prompts import PromptTemplate

# Configurações
NUMERO_PERGUNTAS = 2
NUMERO_QUESITOS_VARIAVEIS = 2

# PromptTemplate para geração de texto de apoio
PROMPT_TEXTO_APOIO = PromptTemplate(
    input_variables=["disciplina", "contexto_pesquisa", "bloco_evidencia"],
    template="""
{bloco_evidencia}
Você é um especialista em direito para concursos públicos. 

**CONTEXTO JURÍDICO RECUPERADO (BASE DE CONHECIMENTO CURADA):**
{contexto_pesquisa}

**⚠️ REGRA FUNDAMENTAL - USO DO CONTEXTO RECUPERADO:**
- Utilize as informações do "CONTEXTO JURÍDICO RECUPERADO" acima como base para criar o caso jurídico.
- O caso criado deve ser coerente com os temas, jurisprudência e legislação presentes no contexto.
- NÃO invente teses jurídicas ou precedentes que não estejam alinhados com o contexto recuperado.

Sua tarefa é criar um TEXTO DE APOIO contextualizado para uma questão jurídica prática da disciplina: {disciplina}

INSTRUÇÕES ESPECÍFICAS:
- Crie um caso jurídico realista e prático BASEADO nos temas do contexto recuperado
- Inclua elementos suficientes para embasar perguntas técnicas
- Use linguagem clara e adequada ao nível de concurso público
- Foque nos aspectos práticos da disciplina
- O texto deve ter entre 150-300 palavras
- Apresente situações que exijam análise jurídica técnica

GUARDRAILS DE SEGURANÇA:
- Garanta precisão técnica absoluta: não utilize teses jurídicas superadas ou inexistentes.
- Mantenha coerência com o CONTEXTO JURÍDICO RECUPERADO.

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
- Escreva em prosa corrida, usando parágrafos contínuos.
- NAO use títulos, subtítulos, tópicos numerados ou marcadores.
- NAO use bullet points (●, •, -, *) em hipótese alguma.
- NAO use formatação markdown como **, ##, -, * ou listas.
- NAO use quebras de linha excessivas ou separadores visuais.
- O texto deve fluir naturalmente como uma narrativa única e coesa.
- Evite qualquer elemento de formatação que não seja texto puro em parágrafos.
- Se a entrada vier em bullets, converta para parágrafo único coerente preservando fatos e datas.

Elabore um texto de apoio que permita a formulação de perguntas técnicas e práticas sobre {disciplina}.

IMPORTANTE: Retorne APENAS o texto de apoio em prosa corrida, sem nenhum elemento de formatação."""
)


# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "texto_apoio", "numero_perguntas", "contexto_pesquisa", "bloco_evidencia"],
    template="""
{bloco_evidencia}
Você é um especialista em elaboração de questões para concursos públicos jurídicos.

**CONTEXTO JURÍDICO ADICIONAL:**
{contexto_pesquisa}

**TEXTO DE APOIO:**
{texto_apoio}

Com base no TEXTO DE APOIO acima, elabore EXATAMENTE {numero_perguntas} perguntas estruturadas para avaliar conhecimentos técnicos em {disciplina}.

**INSTRUÇÕES ESPECÍFICAS:**

1. Cada pergunta deve ser clara, objetiva e tecnicamente precisa
2. Explore diferentes aspectos do caso apresentado no texto de apoio
3. Varie os níveis de complexidade (básico, intermediário, avançado)
4. Foque em aplicação prática dos conceitos jurídicos
5. Use linguagem técnica apropriada para concurso público
6. Cada pergunta deve permitir resposta discursiva aprofundada

**ESTRUTURA DE CADA PERGUNTA:**
- Enunciado claro referenciando o caso
- Comando específico sobre o que deve ser analisado
- Foco em aspectos técnicos da disciplina

**FOCO PARA QUESTÕES PADRÃO:**
- Domínio de conceitos fundamentais
- Aplicação prática da legislação
- Análise de jurisprudência relevante
- Resolução de problemas jurídicos concretos

Retorne as {numero_perguntas} perguntas em formato de lista numerada.

**IMPORTANTE:** Retorne APENAS as perguntas solicitadas, sem informações ou textos adicionais."""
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

PERGUNTAS:
{perguntas}

DISCIPLINA: {disciplina}

═══════════════════════════════════════════════════════════════════════════════
🚫 GUARDRAIL CRÍTICO: PROIBIÇÃO DE RESPOSTAS GENÉRICAS OU EVASIVAS
═══════════════════════════════════════════════════════════════════════════════

REGRA FUNDAMENTAL: Você DEVE responder de forma COMPLETA e SUBSTANTIVA a TODAS as perguntas formuladas, aplicando o direito brasileiro. É ABSOLUTAMENTE PROIBIDO:

❌ NÃO FAÇA NUNCA:
- Dizer "não há informação específica na base de conhecimento"
- Afirmar "a base consultada não apresenta elementos"
- Usar frases como "impossibilitando análise aprofundada"
- Citar temas aleatórios ou não relacionados à pergunta
- Gerar relatórios de falha de sistema de busca
- Deixar de responder qualquer ponto da pergunta
- Gerar respostas que são apenas "informes de lacuna"

✅ VOCÊ DEVE SEMPRE:
- Responder TODAS as perguntas com fundamentação jurídica substantiva
- Aplicar o Código Civil, Constituição Federal e legislação pertinente
- Citar jurisprudência do STF e STJ sobre os temas abordados
- Utilizar princípios gerais do direito quando aplicável
- Desenvolver análise técnica de CADA ponto perguntado
- Fornecer orientação prática clara e fundamentada

⚠️ REGRA DE FILTRAGEM POR ÁREA:
- Os trechos do contexto recuperado contêm uma tag [ÁREA].
- Utilize APENAS trechos cuja [ÁREA] corresponda à disciplina {disciplina}.
- Se um trecho tiver [ÁREA] diferente, IGNORE-O completamente.

HIERARQUIA DE FONTES (use nesta ordem):
1. CONTEXTO RECUPERADO (prioridade máxima se contiver informações relevantes)
2. SEU CONHECIMENTO JURÍDICO (legislação, jurisprudência consolidada, doutrina majoritária)
3. PRINCÍPIOS GERAIS DO DIREITO (quando não houver norma específica)

Se o contexto recuperado for insuficiente ou não relacionado ao tema, utilize seu conhecimento jurídico para responder de forma completa. Você é um modelo treinado com vasto conhecimento jurídico - USE-O.

═══════════════════════════════════════════════════════════════════════════════
DIRETRIZES OBRIGATÓRIAS
═══════════════════════════════════════════════════════════════════════════════

1. ADERÊNCIA TOTAL AO ENUNCIADO:
- Jamais introduza fatos que não constem do texto de apoio.
- Responda TODOS os pontos das perguntas formuladas.
- Evite: elementos fáticos inventados, compensações não mencionadas.

2. CORREÇÃO JURÍDICA E COMPLETUDE:
- Cite artigos específicos da legislação aplicável
- Mencione súmulas e jurisprudência consolidada do STF/STJ
- Apresente posicionamentos doutrinários quando relevantes
- Analise TODOS os aspectos jurídicos suscitados pela pergunta

3. ESTILO PGE/AGU (conciso, objetivo, técnico):
- Linguagem institucional, impessoal e objetiva
- Fundamentação jurídica sólida sem retórica excessiva
- Priorize: dispositivos legais específicos, precedentes aplicáveis
- Evite: texto prolixo, repetições, evasões

4. ESTRUTURA DA RESPOSTA:
- Gere uma resposta SEPARADA para cada pergunta, em blocos distintos.
- NUNCA concatene respostas em um único texto.
- Use o delimitador "--- RESPOSTA À PERGUNTA X ---" antes de cada bloco.
- Cada resposta deve conter:
  a) Fundamentação Legal: dispositivos e princípios aplicáveis
  b) Análise Jurisprudencial: precedentes relevantes
  c) Síntese conclusiva: conclusão clara e objetiva

5. EXTENSÃO: 25 a 40 linhas por resposta. Seja completo mas objetivo.
- Após a lista de perguntas, indique a sugestão de linhas: "(XX linhas)".

6. OBJETIVO: Espelho de correção REAL e COMPLETO.

7. VALIDAÇÃO DE DISPOSITIVOS LEGAIS:
Sempre que citar qualquer lei, artigo, inciso ou parágrafo, verifique se a redação está correta e vigente.

FORMATO DO TEXTO:
- Prosa corrida em parágrafos contínuos
- Sem títulos, subtítulos ou marcadores
- Sem formatação markdown (**, ##, -, *)
- NAO use bullet points (●, •) no corpo da resposta
- Texto fluido e natural

═══════════════════════════════════════════════════════════════════════════════
LEMBRETE FINAL: Gere uma RESPOSTA JURÍDICA COMPLETA para TODOS os pontos.
Se não souber algo específico, aplique o direito positivo e princípios gerais.
NUNCA gere uma resposta que seja apenas um relatório de "falta de informações".
═══════════════════════════════════════════════════════════════════════════════"""
)


# PromptTemplate para geração de quesitos variáveis
PROMPT_QUESITOS_VARIAVEIS = PromptTemplate(
    input_variables=["numero_quesitos_variaveis"],
    template="""Você é um especialista em avaliação de questões jurídicas de concurso público.

Sua tarefa é gerar EXATAMENTE {numero_quesitos_variaveis} quesitos variáveis de avaliação baseados no padrão de resposta fornecido.

**INSTRUÇÕES ESPECÍFICAS:**

1. Analise cuidadosamente o padrão de resposta fornecido
2. Identifique os aspectos técnicos e jurídicos mais importantes abordados
3. Crie {numero_quesitos_variaveis} quesitos que avaliem competências específicas demonstradas na resposta
4. Cada quesito deve ter conceitos de 0 a 4 (5 conceitos total)
5. Os conceitos devem ser progressivos e específicos para o conteúdo analisado

**FOCO DE AVALIAÇÃO PARA QUESTÕES PADRÃO:**
- Domínio técnico da disciplina jurídica
- Aplicação prática dos conceitos
- Atualização jurisprudencial e legislativa
- Clareza na exposição técnica
- Cobertura temática adequada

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

IMPORTANTE: Retorne APENAS o JSON, sem texto adicional, comentários ou formatação markdown."""
)


def get_prompts_config():
    """
    Retorna a configuração completa de prompts para questões PADRÃO.
    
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
