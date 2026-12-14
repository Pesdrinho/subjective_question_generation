"""
Regras do comando da questão (etapa `gerar_perguntas`).

O comando é a frase que o candidato lê depois do caso. Se ela lista o que deve
ser tratado (preliminares, prejudiciais, ônus da prova, efeito suspensivo,
requisitos de admissibilidade...), entrega parte do espelho: identificar as
teses é justamente o que a prova avalia.

Os textos daqui entram por concatenação nos `PromptTemplate` de cada
modalidade; por isso não podem conter chaves.
"""

# Peça: o comando para no "em favor de quem". Exemplo real do problema:
# "...redija a peça processual cabível para a defesa dos interesses da empresa,
# abordando toda a matéria de defesa pertinente, ... inclusive no que tange aos
# pressupostos da gratuidade judiciária, às questões prejudiciais, ao ônus da
# prova..." — deveria terminar em "interesses da empresa."
REGRAS_COMANDO_PECA = """
REGRAS DO COMANDO — não negociáveis:
O comando é UMA frase curta com três elementos, e NADA além deles:
  1. a posição do candidato, tirada do texto de apoio ("Na qualidade de Procurador do Estado", "Na qualidade de advogado da empresa X");
  2. a ordem genérica de elaborar a peça ("redija a peça processual cabível", "interponha o recurso cabível", "ajuíze a medida judicial cabível");
  3. em favor de quem ("para a defesa dos interesses de X").
Termine a frase aí, com ponto final.

É PROIBIDO no comando:
❌ dizer o nome da peça ou do recurso (contestação, apelação, agravo de instrumento, recurso especial, recurso extraordinário, mandado de segurança, ação civil pública...) — identificar a peça é parte da avaliação;
❌ listar, sugerir ou delimitar o que deve ser tratado: preliminares, nulidades, prejudiciais, prescrição, decadência, mérito, ônus da prova, provas, gratuidade, tutela, efeito suspensivo, requisitos de admissibilidade, prequestionamento, repercussão geral, violação a lei ou à Constituição, pedidos;
❌ indicar o órgão ou o tribunal para onde a peça vai;
❌ continuar a frase com "abordando", "alegando", "arguindo", "demonstrando", "fundamentando", "requerendo", "pleiteando", "considerando", "inclusive", "especialmente", "bem como", "no que tange", "de modo a", "com o objetivo de";
❌ acrescentar uma segunda frase ("Em sua peça...", "No mérito...", "A peça deve observar...");
❌ citar artigo, lei, súmula, tese ou tribunal.

TESTE ANTES DE ENTREGAR: se alguma palavra do comando ajudar o candidato a descobrir qual é a peça ou o que alegar, apague-a."""

# Parecer: pede o parecer sobre a consulta, sem roteiro de pontos.
REGRAS_COMANDO_PARECER = """
REGRAS DO COMANDO — não negociáveis:
O comando é UMA frase curta: a posição do candidato, tirada do texto de apoio, e o pedido de parecer sobre a consulta narrada.
Exemplo: "Na qualidade de Procurador do Estado, emita parecer jurídico sobre a consulta formulada."
Termine a frase aí, com ponto final.

É PROIBIDO no comando:
❌ listar, numerar ou sugerir os pontos que o parecer deve enfrentar ("(a)...", "(i)...", "aborde obrigatoriamente", "manifestando-se sobre", "distinguindo");
❌ antecipar institutos, teses, distinções, normas, súmulas ou tribunais;
❌ continuar a frase com "abordando", "considerando", "inclusive", "especialmente", "bem como", "no que tange", ou acrescentar uma segunda frase.
A dúvida concreta já está no texto de apoio; identificar as questões jurídicas é parte da avaliação.

TESTE ANTES DE ENTREGAR: se alguma palavra do comando ajudar o candidato a descobrir o que analisar ou concluir, apague-a."""

# Padrão: a pergunta delimita o tema (ela é a própria pergunta), mas sem roteiro.
REGRAS_PERGUNTA_PADRAO = """
REGRAS DAS PERGUNTAS — não negociáveis:
Cada pergunta é direta: aponta o problema do caso a ser resolvido e pede a solução fundamentada. Ela delimita O QUE responder, nunca COMO responder.

É PROIBIDO em cada pergunta:
❌ roteiro de resposta: "Na resposta, aborde...", "abordando", "considerando", "inclusive", "especialmente", "distinguindo", itens "(a)", "(i)";
❌ antecipar o instituto, a tese, a distinção, a norma, a súmula ou o tribunal que resolve a questão;
❌ formular a pergunta de modo que ela já contenha a resposta ("É sustentável a tese de que X configura Y?").

TESTE ANTES DE ENTREGAR: se a pergunta indicar ao candidato o fundamento ou a conclusão, reescreva-a."""
