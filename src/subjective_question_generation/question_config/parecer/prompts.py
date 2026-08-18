"""
Configuração de prompts para questões PARECER.

Este módulo define os PromptTemplates do Langchain para geração
de questões jurídicas do tipo PARECER.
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
Você é um especialista em direito para concursos públicos e elaboração de pareceres jurídicos.

**CONTEXTO JURÍDICO RECUPERADO:**
{contexto_pesquisa}

Sua tarefa é criar um TEXTO DE APOIO contextualizado para uma questão de PARECER JURÍDICO na disciplina: {disciplina}

INSTRUÇÕES ESPECÍFICAS:
- Crie uma situação complexa que demande análise jurídica aprofundada
- Apresente um caso com múltiplas questões jurídicas interligadas
- Inclua elementos que exijam consulta doutrinária e jurisprudencial
- Use linguagem técnica apropriada para pareceres
- O texto deve ter entre 200-400 palavras
- Apresente dilemas jurídicos que demandem posicionamento fundamentado
- Lembre-se que o parecer é atuação consultiva e não judicial.

GUARDRAILS DE SEGURANÇA:
- Garanta precisão técnica absoluta nas teses jurídicas apresentadas.
- Evite criar situações que contradigam frontalmente súmulas vinculantes ou jurisprudência consolidada.
- O caso deve permitir uma solução técnica viável.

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

Elabore um texto de apoio que permita a formulação de perguntas para um parecer técnico sobre {disciplina}.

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

Com base no TEXTO DE APOIO acima, elabore EXATAMENTE {numero_perguntas} perguntas estruturadas para um PARECER JURÍDICO na disciplina: {disciplina}.

**INSTRUÇÕES ESPECÍFICAS:**

1. Cada pergunta deve exigir análise jurídica aprofundada
2. Formule questões que demandem fundamentação técnica
3. Explore diferentes aspectos jurídicos do caso
4. Varie entre questões de análise, interpretação e orientação prática
5. Use linguagem técnica apropriada para pareceres
6. Cada pergunta deve permitir resposta estruturada e fundamentada

**ESTRUTURA DE CADA PERGUNTA PARA PARECER:**
- Solicitação de análise jurídica específica
- Pedido de fundamentação legal, jurisprudencial e doutrinária
- Orientação sobre procedimentos ou consequências
- Conclusão técnica sobre viabilidade ou legalidade

**FOCO PARA QUESTÕES DE PARECER:**
- Análise de legalidade de atos
- Interpretação de normas complexas
- Orientação para tomada de decisões
- Fundamentação técnica especializada
- Análise de riscos jurídicos

Retorne as {numero_perguntas} perguntas em formato de lista numerada, estruturadas como solicitações típicas de parecer.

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
- Fazer um parecer que é apenas um "informe de lacuna"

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

Se o contexto recuperado for insuficiente ou não relacionado ao tema, utilize seu conhecimento jurídico para responder de forma completa, citando dispositivos legais, jurisprudência e doutrina pertinentes. Você é um modelo treinado com vasto conhecimento jurídico - USE-O.

═══════════════════════════════════════════════════════════════════════════════
DIRETRIZES OBRIGATÓRIAS
═══════════════════════════════════════════════════════════════════════════════

1. ADERÊNCIA TOTAL AO ENUNCIADO:
- Jamais introduza fatos que não constem do texto de apoio.
- Responda TODOS os pontos das perguntas formuladas.
- O parecer é atuação consultiva (não judicial).

2. CORREÇÃO JURÍDICA E COMPLETUDE:
- Cite artigos específicos da legislação aplicável (Código Civil, CF/88, etc.)
- Mencione súmulas e jurisprudência consolidada do STF/STJ
- Apresente posicionamentos doutrinários quando relevantes
- Analise TODOS os aspectos jurídicos suscitados pela pergunta

3. ESTILO PGE/AGU (conciso, objetivo, técnico):
- Linguagem institucional, impessoal e objetiva
- Fundamentação jurídica sólida sem retórica excessiva
- Priorize: dispositivos legais específicos, precedentes aplicáveis
- Evite: texto prolixo, repetições, evasões

4. ESTRUTURA DO PARECER:
- Cabeçalho: número do parecer, interessado, assunto
- Ementa: resumo conciso do conteúdo e conclusão (SEM número de processo ou nome de juiz)
- Relatório: resumo da consulta e fatos relevantes
- Fundamentação Jurídica: análise COMPLETA de cada ponto com base legal
- Conclusão: resposta objetiva e orientação prática clara
- Fechamento: local, data e identificação

5. EXTENSÃO: 25 a 35 linhas na fundamentação. Seja completo mas objetivo.
- Após a lista de perguntas, indique a sugestão de linhas: "(XX linhas)".

6. OBJETIVO: Parecer técnico REAL, não relatório de sistema.

7. VALIDAÇÃO DE DISPOSITIVOS LEGAIS:
Sempre que citar qualquer lei, artigo, inciso ou parágrafo, verifique se a redação está correta e vigente.

FORMATO DO TEXTO:
- Prosa corrida em parágrafos contínuos
- Divisões estruturais essenciais do parecer mantidas
- Sem formatação markdown excessiva (**, ##, -, *)
- NAO use bullet points (●, •) no corpo da resposta
- Texto fluido e natural

═══════════════════════════════════════════════════════════════════════════════
LEMBRETE FINAL: Gere um PARECER JURÍDICO COMPLETO respondendo a TODOS os pontos.
Se não souber algo específico, aplique o direito positivo e princípios gerais.
NUNCA gere uma resposta que seja apenas um relatório de "falta de informações".
═══════════════════════════════════════════════════════════════════════════════"""
)


# PromptTemplate para geração de quesitos variáveis
PROMPT_QUESITOS_VARIAVEIS = PromptTemplate(
    input_variables=["numero_quesitos_variaveis"],
    template="""Você é um especialista em avaliação de questões jurídicas de concurso público.

Sua tarefa é gerar EXATAMENTE {numero_quesitos_variaveis} quesitos variáveis de avaliação baseados no padrão de resposta fornecido para uma questão tipo PARECER.

**INSTRUÇÕES ESPECÍFICAS:**

1. Analise cuidadosamente o padrão de resposta fornecido
2. Identifique os aspectos técnicos e jurídicos específicos do parecer
3. Crie {numero_quesitos_variaveis} quesitos que avaliem competências específicas demonstradas
4. Cada quesito deve ter conceitos de 0 a 4 (5 conceitos total)
5. Os conceitos devem ser progressivos e específicos para o conteúdo analisado

**FOCO DE AVALIAÇÃO PARA QUESTÕES PARECER:**
- Capacidade de análise jurídica aprofundada
- Qualidade da fundamentação legal e doutrinária
- Estrutura formal adequada do parecer
- Orientação prática clara ao órgão consultante
- Utilização de precedentes e jurisprudência
- Linguagem técnica apropriada
- Conclusão objetiva e fundamentada

**FORMATO DE RESPOSTA OBRIGATÓRIO (JSON):**
Exemplo:
{{
  "quesitos_variaveis": [
    {{
      "nome": "Nome do Primeiro Quesito",
      "conceito_0": "Descrição do conceito 0",
      "conceito_1": "Descrição do conceito 1", 
      "conceito_2": "Descrição do conceito 2",
      "conceito_3": "Descrição do conceito 3",
      "conceito_4": "Descrição do conceito 4"
    }},
    {{
      "nome": "Nome do Segundo Quesito",
      "conceito_0": "Descrição do conceito 0",
      "conceito_1": "Descrição do conceito 1",
      "conceito_2": "Descrição do conceito 2", 
      "conceito_3": "Descrição do conceito 3",
      "conceito_4": "Descrição do conceito 4"
    }}
  ]
}}

IMPORTANTE: 
- Retorne APENAS o JSON, sem texto adicional, comentários ou formatação markdown
- Gere {numero_quesitos_variaveis} quesitos específicos para adequada avaliação de pareceres
- Cada quesito deve focar em um aspecto específico da qualidade do parecer"""
)


def get_prompts_config():
    """
    Retorna a configuração completa de prompts para questões PARECER.
    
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
