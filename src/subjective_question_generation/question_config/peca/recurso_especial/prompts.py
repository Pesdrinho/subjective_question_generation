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
    input_variables=["disciplina"],
    template="""Com base na disciplina de {disciplina}, você deve gerar uma situação fática que resultou em um
ACÓRDÃO desfavorável proferido por Tribunal de Justiça ou Tribunal Regional Federal que NECESSARIAMENTE 
enseja Recurso Especial para questão de concurso oral jurídico.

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

**ELEMENTOS ESPERADOS:**
- Trajetória processual completa até o acórdão recorrido
- Violação específica à lei federal claramente identificada
- Fundamentos para prequestionamento da matéria
- Elementos que permitam enquadramento no art. 105, III, CF
- Prejuízo ao órgão público que justifique o recurso

**OUTPUT ESPERADO:**
[Situação fática para elaboração de Recurso Especial]

**ELEMENTOS PROCESSUAIS PRESENTES:**
- [Acórdão recorrido e suas características]
- [Violação à lei federal identificada]
- [Prequestionamento da matéria]
- [Enquadramento constitucional (art. 105, III, CF)]
- [Relevância da questão federal]

**IMPORTANTE:** Retorne APENAS o texto de apoio solicitado, sem informações ou textos adicionais."""
)

# PromptTemplate para geração de perguntas estruturadas
PROMPT_PERGUNTAS = PromptTemplate(
    input_variables=["disciplina", "texto_apoio", "numero_perguntas"],
    template="""**TEXTO DE APOIO:**
{texto_apoio}

Com base na situação fática apresentada acima, elabore uma pergunta para um RECURSO ESPECIAL na disciplina: {disciplina}
que contemple todos os elementos formais e jurídicos necessários."""
)

# PromptTemplate para geração de padrão de resposta
PROMPT_PADRAO_RESPOSTA = PromptTemplate(
    input_variables=["disciplina", "texto_apoio"],
    template="""Com base no TEXTO DE APOIO, elabore uma estrutura completa de resposta para um RECURSO ESPECIAL para a disciplina: {disciplina}

**TEXTO DE APOIO:**
{texto_apoio}

**ESTRUTURA ESSENCIAL:**

O padrão de resposta deve conter as duas partes obrigatórias do Recurso Especial:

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

**IMPORTANTE:** Retorne APENAS o texto do recurso especial, sem nenhum outro texto adicional."""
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

**IMPORTANTE:** 
- Retorne SOMENTE um JSON válido 
- NÃO adicione texto, comentários ou formatação markdown
- Use exatamente {numero_quesitos_variaveis} quesitos
- Gere exatamente {numero_quesitos_variaveis} quesitos jurídicos específicos para adequada avaliação de recurso especial"""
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

