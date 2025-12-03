"""
Configuração de prompts para RECURSO EXTRAORDINÁRIO.

Este módulo define os PromptTemplates do Langchain para geração
de questões sobre recurso extraordinário.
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
enseja Recurso Extraordinário para questão de concurso oral jurídico.

**INSTRUÇÕES ESPECÍFICAS PARA RECURSO EXTRAORDINÁRIO:**
- Gere uma situação fática que culminou em ACÓRDÃO desfavorável de TJ/TRF
- A decisão deve NECESSARIAMENTE ensejar Recurso Extraordinário ao STF
- Apresente trajetória processual completa (1ª instância → 2ª instância → necessidade de RE)
- Inclua violação específica e DIRETA à CONSTITUIÇÃO FEDERAL
- Foque em: violação direta à CF, declaração de inconstitucionalidade, validação de ato local
- Situação deve permitir enquadramento no art. 102, III, CF
- Demonstre prequestionamento da matéria constitucional no acórdão recorrido
- Evidencie repercussão geral (relevância econômica, política, social ou jurídica)
- Evite violações meramente reflexas (apenas indiretamente constitucionais)
- Linguagem técnica apropriada ao nível do concurso
- Utilize suas ferramentas de pesquisa para garantir atualidade
- Precisão de referências jurisprudenciais e constitucionais
- Relevância dos temas abordados para {disciplina}

**GUARDRAILS DE COMPETÊNCIA (CRÍTICO):**
- O Recurso Extraordinário (STF) julga violação DIRETA da CONSTITUIÇÃO FEDERAL, não de lei federal infraconstitucional.
- MESMO QUE a disciplina envolva legislação infraconstitucional, o caso deve focar na VIOLAÇÃO DIRETA de artigo da CF, e NÃO em mera violação de lei federal (que caberia ao STJ via Recurso Especial).
- JAMAIS crie um caso que exija alegação de violação apenas de lei federal em sede de Recurso Extraordinário.
- Evite violações reflexas ou indiretas à Constituição (quando a ofensa constitucional depende de análise prévia de lei infraconstitucional).
- Evite teses jurídicas equivocadas (ex: não alegue imprescritibilidade se o STF já definiu prescritibilidade).

MECANISMO DE COERÊNCIA TEMPORAL (Chain of Thought Implícito): Antes de gerar o texto do caso, realize a seguinte validação lógica interna:

  1. Defina a Data do Fato (ex: 15/03/2021).
  2. Defina o Prazo Prescricional aplicável (ex: 3 anos).
  3. Calcule mentalmente a Data Limite (ex: 15/03/2024).
  4. Defina a Data do Ajuizamento/Citação:
    - Se o gabarito exige arguição de prescrição, esta data DEVE ser posterior à Data Limite (ex: escolha 10/04/2024).
    - Se não deve haver prescrição, a data DEVE ser anterior.
  5. Obrigatório: Escreva todas as datas por extenso e completas (DD/MM/AAAA) no texto final para evitar ambiguidades matemáticas.

O texto de apoio deve ser uma narrativa contínua, em parágrafos, sem títulos, listas, numeração ou marcações explícitas de tópicos.
Não é necessário transcrever o acórdão; descreva apenas, de forma sintética, o conteúdo essencial da decisão, seus fundamentos centrais e a conclusão, sem redigir a peça decisória.
Evite frases que expliquem a própria organização do texto (como "serão analisados os seguintes pontos" ou expressões semelhantes); apenas apresente a trajetória processual, o contexto fático-processual e os elementos constitucionais relevantes de forma integrada.
Não apresente respostas prontas, teses recursais completas ou conclusões explícitas sobre como o STF deve julgar o caso; limite-se a expor os elementos que justificam a possibilidade de interposição de Recurso Extraordinário, sem indicar qual seria a solução correta.

**ELEMENTOS ESPERADOS:**
- Trajetória processual completa até o acórdão recorrido
- Violação DIRETA à Constituição Federal claramente identificada
- Fundamentos para prequestionamento da matéria constitucional
- Elementos que permitam enquadramento no art. 102, III, CF
- Demonstração de repercussão geral da questão
- Prejuízo ao órgão público que justifique o recurso

**OUTPUT ESPERADO:**
[Situação fática para elaboração de Recurso Extraordinário]

**ELEMENTOS PROCESSUAIS PRESENTES:**
- [Acórdão recorrido e suas características constitucionais]
- [Violação direta à Constituição Federal identificada]
- [Prequestionamento da matéria constitucional]
- [Enquadramento constitucional (art. 102, III, CF)]
- [Repercussão geral da questão]

**IMPORTANTE:** Retorne APENAS o texto de apoio solicitado, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "texto_apoio", "numero_perguntas"],
    template="""Com base na situação fática apresentada no texto de apoio, elabore um comando (pergunta) para elaboração de RECURSO EXTRAORDINÁRIO na disciplina: {disciplina}.

**TEXTO DE APOIO:**
{texto_apoio}

**INSTRUÇÕES PARA O COMANDO:**
- O comando deve colocar o candidato na posição de Procurador/Advogado Público.
- Deve solicitar explicitamente a interposição da medida judicial cabível para impugnar o acórdão perante o STF.
- Deve orientar para que sejam alegadas violações constitucionais e demonstrada a repercussão geral.
- Não peça JSON. Retorne apenas o texto da pergunta/comando.

**MODELO DE COMANDO:**
"Na qualidade de Procurador do Estado, interponha o recurso cabível para levar a discussão constitucional ao Supremo Tribunal Federal, demonstrando os requisitos específicos de admissibilidade."

Retorne o comando da questão.

**IMPORTANTE:** Retorne APENAS o texto da pergunta, sem formatação JSON."""
)

# PromptTemplate para geração de padrão de resposta
PROMPT_PADRAO_RESPOSTA = PromptTemplate(
    input_variables=["disciplina", "perguntas", "texto_apoio"],
    template="""Com base na PERGUNTA e no TEXTO DE APOIO, elabore uma estrutura completa de resposta para um RECURSO EXTRAORDINÁRIO para a disciplina: {disciplina}

**TEXTO DE APOIO:**
{texto_apoio}

**PERGUNTA:**
{perguntas}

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

**ELEMENTOS TÉCNICOS ESPECÍFICOS:**
- Demonstração do enquadramento no art. 102, III, CF
- Análise rigorosa dos filtros de admissibilidade
- Comprovação do prequestionamento constitucional
- Observância da Súmula 279 do STF
- Demonstração robusta de repercussão geral
- Distinção clara entre violação direta e reflexa
- Argumentação sobre supremacia constitucional
- Análise da cláusula de reserva de plenário (quando aplicável)
- Técnica recursal apropriada para o STF
- Linguagem jurídica constitucional precisa e técnica

**ANÁLISE DE DATAS E PRAZOS NA RESPOSTA:**
Ao redigir o tópico da tempestividade ou da prescrição:
- Explicite a contagem do prazo no texto da peça (ex: "Considerando o evento em X e o ajuizamento em Y, decorreu o prazo de Z...").
- Garanta que a conclusão jurídica (prescrito/não prescrito) seja matematicamente coerente com as datas fornecidas no TEXTO DE APOIO.

**OUTPUT ESPERADO:**
[Estrutura completa de resposta para Recurso Extraordinário com todos os elementos formais e jurídicos]

**IMPORTANTE:** Retorne APENAS o texto do recurso extraordinário, sem nenhum outro texto adicional."""
)

# PromptTemplate para geração de quesitos variáveis
PROMPT_QUESITOS_VARIAVEIS = PromptTemplate(
    input_variables=["numero_quesitos_variaveis"],
    template="""Você é um especialista em avaliação de peças processuais recursais de concurso público.

Sua tarefa é gerar EXATAMENTE {numero_quesitos_variaveis} quesitos variáveis de avaliação baseados no padrão de resposta fornecido para um RECURSO EXTRAORDINÁRIO.

**INSTRUÇÕES ESPECÍFICAS:**

1. Analise cuidadosamente o padrão de resposta fornecido
2. Identifique os aspectos técnicos e constitucionais mais importantes abordados
3. Crie {numero_quesitos_variaveis} quesitos que avaliem competências específicas demonstradas na resposta
4. Cada quesito deve ter conceitos de 0 a 4 (5 conceitos total)
5. Os conceitos devem ser progressivos e específicos para o conteúdo analisado

**FOCO DE AVALIAÇÃO PARA RECURSO EXTRAORDINÁRIO:**
- Análise dos requisitos de admissibilidade do RE
- Demonstração do enquadramento no art. 102, III, CF
- Comprovação do prequestionamento da matéria constitucional
- Demonstração robusta de repercussão geral
- Distinção entre violação direta e reflexa à CF
- Técnica recursal apropriada para o STF

**INSTRUÇÃO DE GABARITO NOS QUESITOS:**
- Ao criar os critérios de avaliação (conceitos), inclua a FUNDAMENTAÇÃO LEGAL/CONSTITUCIONAL esperada.
- Exemplo: em vez de apenas "Arguiu repercussão geral", use "Arguiu preliminar de repercussão geral fundamentando na relevância social/jurídica conforme art. 1.035 CPC e art. 102, § 3º, CF".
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
        "conceito_3": "Abordou corretamente com citação constitucional.",
        "conceito_4": "Abordou com excelência, citando art. X da CF e jurisprudência Y."
      }}
    }}
  ]
}}

**IMPORTANTE:** 
- Retorne SOMENTE um JSON válido 
- NÃO adicione texto, comentários ou formatação markdown
- Use exatamente {numero_quesitos_variaveis} quesitos
- Gere exatamente {numero_quesitos_variaveis} quesitos jurídicos específicos para adequada avaliação de recurso extraordinário
- INCLUA O GABARITO LEGAL/JURISPRUDENCIAL NOS CRITÉRIOS DE PONTUAÇÃO MÁXIMA."""
)


def get_prompts_config():
    """
    Retorna a configuração completa de prompts para RECURSO EXTRAORDINÁRIO.
    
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
