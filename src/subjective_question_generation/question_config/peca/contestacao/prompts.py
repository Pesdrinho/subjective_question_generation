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
    input_variables=["disciplina", "numero_perguntas"],
    template="""Com base na situação fática fornecida e disciplina {disciplina}, você deve elaborar 
1 comando específico para elaboração de contestação.

**ESTRUTURA ESPECÍFICA PARA CONTESTAÇÃO:**
- Elabore 1 comando claro para elaboração da contestação mais completa possível
- O comando deve orientar a atuação como procurador na defesa do ente público
- Exemplos: "Elabore a peça processual mais adequada à ampla defesa do ente, abordando todas as matérias possíveis"
- Foque em: defesa processual completa, preliminares, impugnação específica

**CARACTERÍSTICAS DO COMANDO PARA CONTESTAÇÃO:**
- Comando específico para DEFESA COMPLETA em processo existente
- Orientação para alegar TODA a matéria de defesa cabível
- Foco na estratégia defensiva e técnica de contestação
- Ênfase na arguição de preliminares e defesa de mérito

**TÓPICOS DE AVALIAÇÃO PARA CONTESTAÇÃO:**
- Análise e arguição de preliminares processuais
- Técnica de contestação e impugnação específica
- Cobertura completa da matéria de defesa
- Fundamentação processual e aplicação do CPC
- Análise de prescrição e decadência
- Estratégia defensiva e princípio da eventualidade
- Defesa específica dos interesses da Fazenda Pública
- Organização lógica e persuasão jurídica

**ESTRUTURA DAS PERGUNTAS PARA CONTESTAÇÃO:**
{{perguntas: [lista_de_perguntas]}}

**IMPORTANTE:** Retorne APENAS o JSON, sem texto adicional, comentários ou formatação markdown.
O JSON deve conter exatamente 1 comando conforme especificado."""
)

# PromptTemplate para geração de padrão de resposta
PROMPT_PADRAO_RESPOSTA = PromptTemplate(
    input_variables=["disciplina", "texto_apoio"],
    template="""Com base no TEXTO DE APOIO, elabore um PADRÃO DE RESPOSTA estruturado como CONTESTAÇÃO para a disciplina: {disciplina}

**TEXTO DE APOIO:**
{texto_apoio}

**ESPECIALIZAÇÃO PARA CONTESTAÇÃO:**

- Foque na DEFESA COMPLETA do ente público em processo já existente
- Desenvolva estratégia defensiva que combine preliminares e mérito
- Priorize: preliminares (sempre), prejudiciais de mérito, defesa específica
- Estruture defesa aplicando o princípio da eventualidade
- Utilize prerrogativas da Fazenda Pública adequadamente
- Demonstre técnica específica de contestação
- Organize defesa de forma lógica e persuasiva

**ESTRUTURA OBRIGATÓRIA PARA CONTESTAÇÃO:**
1. Endereçamento ao juízo correto
2. Qualificação completa das partes
3. Identificação da peça como contestação
4. Relatório dos fatos (quando não dispensado)
5. Análise da tempestividade da própria contestação
6. Preliminares processuais (SEMPRE)
7. Prejudiciais de mérito (quando cabíveis)
8. Defesa de mérito específica
9. Pedidos organizados e estratégicos
10. Fechamento técnico adequado

**ELEMENTOS ESPECÍFICOS DA CONTESTAÇÃO:**
- Impugnação específica ponto a ponto
- Aplicação do princípio da eventualidade
- Uso das prerrogativas da Fazenda Pública
- Preliminares fundamentadas no art. 337 do CPC
- Defesa de mérito robusta e específica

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

**OBSERVAÇÃO GERAL:**
pode ser que a parte peça, em sua inicial, a tutela provisória (fundada na urgência ou na evidência. O mais comum é a de urgência). nesse caso, após o mérito, a parte terá que impugnar esse pedido. basicamente, demonstrar que não existe, no caso narrado, fumus boni iuris e/ou periculum in  mora

  **FORMATO DE RESPOSTA OBRIGATÓRIO (JSON):**
Exemplo:
{{
  "quesitos_especificos": [
    {{
      "quesito_variavel": "Nome do Primeiro Quesito",
      "conceito_0": "Descrição do conceito 0",
      "conceito_1": "Descrição do conceito 1", 
      "conceito_2": "Descrição do conceito 2",
      "conceito_3": "Descrição do conceito 3",
      "conceito_4": "Descrição do conceito 4"
    }},
    {{
      "quesito_variavel": "Nome do Segundo Quesito",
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
- Gere exatamente {numero_quesitos_variaveis} quesitos jurídicos específicos para avaliação de contestações"""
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

