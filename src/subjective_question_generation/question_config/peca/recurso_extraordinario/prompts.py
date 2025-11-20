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
    input_variables=["disciplina", "numero_perguntas"],
    template="""Com base na situação fática apresentada, elabore uma pergunta para um RECURSO EXTRAORDINÁRIO na disciplina: {disciplina}
que contemple todos os elementos formais e jurídicos necessários."""
)

# PromptTemplate para geração de padrão de resposta
PROMPT_PADRAO_RESPOSTA = PromptTemplate(
    input_variables=["disciplina", "texto_apoio"],
    template="""Com base no TEXTO DE APOIO, elabore uma estrutura completa de resposta para um RECURSO EXTRAORDINÁRIO para a disciplina: {disciplina}

**TEXTO DE APOIO:**
{texto_apoio}

**ESTRUTURA DUAL OBRIGATÓRIA:**

**PARTE I - PETIÇÃO DE INTERPOSIÇÃO:**
- Endereçamento ao Presidente do Tribunal a quo
- Qualificação das partes (Recorrente e Recorrido)
- Identificação da peça como "Recurso Extraordinário"
- Intimação da parte recorrida para contrarrazões
- Juízo de admissibilidade e remessa ao STF
- Retratação (quando cabível - ex: contrário à jurisprudência do STF)
- Fechamento da interposição

**PARTE II - RAZÕES RECURSAIS:**
- Endereçamento ao Supremo Tribunal Federal
- Relatório (exposição dos fatos e do direito)
- Dos Requisitos de Admissibilidade:
  * Cabimento (art. 102, III, CF)
  * Tempestividade (prazo de 30 dias úteis - Fazenda Pública)
  * Dispensa de preparo (prerrogativa da Fazenda Pública)
  * Prequestionamento da matéria constitucional
  * Preliminar de Repercussão Geral
- Do Mérito Recursal:
  * Violação direta à Constituição Federal (alínea "a") OU
  * Declaração de inconstitucionalidade (alínea "b") OU
  * Validação de ato local inconstitucional (alínea "c") OU
  * Conflito federativo (alínea "d")
- Do Pedido de Efeito Suspensivo (quando necessário):
  * Fumus Boni Iuris (probabilidade de provimento)
  * Periculum in Mora (risco de dano grave)
- Dos Pedidos:
  * Conhecimento do recurso
  * Provimento do recurso
  * Reforma do acórdão recorrido
  * Inversão da sucumbência
- Fechamento das razões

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
- Gere exatamente {numero_quesitos_variaveis} quesitos jurídicos específicos para adequada avaliação de recurso extraordinário"""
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

