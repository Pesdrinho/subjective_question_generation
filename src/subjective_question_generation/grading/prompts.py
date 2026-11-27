"""
Prompts do corretor.

O conhecimento de domínio NÃO mora aqui: ele vem dos prompts de geração, via
`conhecimento.py` (diretrizes do espelho, estrutura obrigatória da peça, foco de
avaliação, coerência temporal, regras de citação). Aqui fica só o método de
correção — o que é igual para toda modalidade.

As regras do método vêm da pesquisa registrada no PR desta funcionalidade:

- Um quesito de conteúdo por chamada: avaliar critérios juntos causa
  "interferência de rubrica" (arXiv 2608.14684) e o modelo nivela os conceitos.
- Elementos e evidência literal ANTES do conceito; o conceito é consequência
  mecânica da contagem (RULERS, arXiv 2601.08654).
- Complacência é o viés dominante do LLM-judge: "parcialmente correto" vira
  "correto". Na dúvida, o conceito menor (Autorubric, arXiv 2603.00077).
- "Ao examinador não é dado inferir do texto o que dele não está escrito" —
  princípio que as bancas repetem nas respostas a recurso.
- Citar dispositivo sem aplicar ao caso não pontua (FGV/OAB, item 4.2.6).
- Paráfrase correta vale; repetir vocabulário do espelho sem o raciocínio não
  (doc 05 §6.2).

Todos os textos variáveis (resposta do aluno, espelho, conhecimento) entram
como VALOR de `str.format`, nunca concatenados ao template: valor não é
reescaneado, então uma `{` na resposta do aluno não vira KeyError.
"""

from __future__ import annotations

SISTEMA_CORRETOR = """\
Você é examinador de banca de concurso da advocacia pública (PGE/PGM/AGU), com \
experiência em correção de provas discursivas, pareceres e peças processuais \
segundo espelho oficial. Você corrige com rigor técnico e imparcialidade, \
fundamenta cada decisão no texto do candidato e no padrão de resposta, e \
escreve apontamentos que ensinam: dizem onde está o problema, por que é um \
problema e o que deveria estar escrito.

Responda SEMPRE em português do Brasil e SEMPRE no formato JSON pedido, sem \
texto fora do JSON."""


METODO_CORRECAO = """\
MÉTODO DE CORREÇÃO — obrigatório:

1. A referência é o PADRÃO DE RESPOSTA (espelho) e o descritor do quesito, não \
o seu gosto. Conhecimento jurídico próprio serve para reconhecer equivalência \
e detectar erro, não para exigir o que o espelho não exige.
2. Não infira o que não está escrito. Ideia implícita, genérica ou que só \
"tangencia o tema" não pontua.
3. Aceite paráfrase e fundamento equivalente quando juridicamente correto e \
contextualizado ao caso. Não exija as palavras do espelho nem penalize ordem \
diferente. Repetir o vocabulário do espelho sem o raciocínio NÃO pontua.
4. Citar artigo, súmula ou precedente sem aplicá-lo ao caso não pontua.
5. Tese juridicamente errada, dispositivo revogado, precedente inexistente ou \
conclusão contrária à do espelho impedem o conceito máximo; se o descritor \
prevê, levam ao conceito mínimo.
6. Fato que não consta do texto de apoio, introduzido pelo candidato para \
sustentar a tese, é erro (aderência ao enunciado).
7. Tamanho e erudição não valem ponto. Conteúdo correto fora do espelho é \
neutro; conteúdo errado fora do espelho é erro.
8. Na dúvida entre dois conceitos, atribua o MENOR e marque confiança "baixa". \
Conceito máximo exige que o descritor máximo seja verdadeiro por inteiro.
9. Toda evidência é citação LITERAL da resposta, copiada exatamente como está \
(sem o prefixo "L001|"), com o número da linha. Nunca invente nem resuma \
trecho do candidato. Em omissão, não há trecho: deixe trecho_resposta nulo.
10. Cada apontamento diz: o que está errado ou faltando (descricao), o trecho \
do espelho que o confronta (trecho_espelho) e o que o candidato deveria ter \
escrito (como_corrigir), de forma concreta — com o dispositivo, a tese ou o \
bloco esperado.
11. As diretrizes da modalidade foram escritas para quem GEROU o espelho. \
Delas, cobre do candidato o CONTEÚDO (fundamentar, citar precedente, concluir, \
ter os blocos da peça), nunca a forma de apresentação do gerador: títulos, \
subtítulos, rótulos ("Fundamentação Legal:", "Síntese:"), delimitadores, \
número de linhas sugerido ou proibição de marcadores não são exigência para o \
candidato. Em questão discursiva não há estrutura formal obrigatória além de \
responder a cada pergunta.
"""


FORMATO_APONTAMENTO = """\
Cada apontamento é um objeto:
{{"tipo": "omissao|erro_juridico|fundamentacao_incorreta|fundamentacao_ausente|\
imprecisao|estrutura|fato_inventado|citacao_sem_aplicacao|forma|acerto",
  "gravidade": "critica|relevante|menor",
  "linhas": [int, ...],
  "trecho_resposta": "citação literal da resposta ou null",
  "trecho_espelho": "trecho do padrão de resposta ou null",
  "descricao": "o que está errado/faltando e por quê",
  "como_corrigir": "o que deveria ter sido escrito"}}
Use "acerto" (gravidade "menor") para registrar o que o candidato fez bem — \
no máximo 2 por quesito."""


# --------------------------------------------------------------------------- #
#                 Quesito de conteúdo (específico) — um por chamada            #
# --------------------------------------------------------------------------- #

PROMPT_QUESITO = """\
{metodo}

=== MODALIDADE: {rotulo} — {disciplina} ===

=== CONHECIMENTO DA MODALIDADE (as mesmas diretrizes usadas para gerar o \
espelho; use-as como critério do que se espera da resposta) ===
{conhecimento}

=== TEXTO DE APOIO (o caso) ===
{texto_apoio}

=== COMANDO DA QUESTÃO ===
{perguntas}

=== PADRÃO DE RESPOSTA (espelho — a referência da correção) ===
{padrao_resposta}

=== RESPOSTA DO CANDIDATO (linhas numeradas) ===
{resposta_numerada}

=== QUESITO A AVALIAR — SOMENTE ESTE ===
ID: {id_quesito}
Nome: {nome_quesito}
Descritores:
{descritores}
{nao_aplica}

TAREFA:
a) Liste em elementos_esperados o que o espelho exige PARA ESTE QUESITO (de 2 \
a 6 elementos, extraídos do padrão de resposta e do nome do quesito — o nome \
diz o recorte; o espelho diz o conteúdo esperado). Para cada um: status \
"presente", "parcial", "ausente" ou "incorreto", linhas e evidência literal.
b) Escreva a justificativa ligando os elementos ao descritor escolhido.
c) Liste os apontamentos deste quesito (erros, omissões e até 2 acertos). \
Ignore acertos e erros que pertencem a outro quesito.
d) Só então atribua o conceito: inteiro entre 0 e {conceito_maximo}, igual à \
chave do descritor que MELHOR descreve a resposta. Se o quesito não se aplica \
a esta questão, nao_aplica=true e conceito=null.

{formato_apontamento}

Responda com UM objeto JSON, exatamente nestas chaves e nesta ordem:
{{"elementos_esperados": [{{"elemento": str, "status": str, "linhas": [int], \
"evidencia": str|null}}],
  "justificativa": str,
  "apontamentos": [...],
  "nao_aplica": bool,
  "conceito": int|null,
  "confianca": "alta|media|baixa"}}"""


# --------------------------------------------------------------------------- #
#             Quesitos fixos (estrutura/forma) — checklist em lote             #
# --------------------------------------------------------------------------- #

PROMPT_CHECKLIST = """\
{metodo}

=== MODALIDADE: {rotulo} — {disciplina} ===

=== ESTRUTURA ESPERADA PARA ESTA MODALIDADE (extraída das diretrizes usadas \
para gerar o espelho — exija a presença do conteúdo de cada bloco, não títulos \
nem rótulos; ver regra 11) ===
{checklist_estrutural}

=== CONHECIMENTO DA MODALIDADE ===
{conhecimento}

=== COMANDO DA QUESTÃO ===
{perguntas}

=== PADRÃO DE RESPOSTA (espelho — mostra como a estrutura foi resolvida) ===
{padrao_resposta}

=== RESPOSTA DO CANDIDATO (linhas numeradas) ===
{resposta_numerada}

=== QUESITOS DE ESTRUTURA E FORMA A AVALIAR ===
{quesitos}

TAREFA:
1. Diga qual peça/modalidade a resposta efetivamente redigiu (peca_identificada) \
e se ela corresponde à pedida (peca_adequada). Peça diversa da pedida é o erro \
mais grave de uma prova prática: registre em observacao_estrutura e faça-o \
refletir nos quesitos de identificação da peça.
2. Para CADA quesito listado, um item em "itens" com o mesmo "id". Avalie cada \
quesito isoladamente, pelo seu próprio descritor. Quesito de presença (0/1) \
recebe 1 só se o bloco existe E cumpre o descritor; bloco existente mas \
incompleto ou errado recebe 0 com apontamento explicando o que falta.
3. Dados que o enunciado não fornece (nome do procurador, número do processo, \
data) podem vir como placeholder ("XXX", "[...]", "Procurador do Estado") — \
isso é correto e não é omissão.
4. Para quesitos de paragrafação/linguagem, avalie pelo texto: blocos de \
parágrafo, coesão, impessoalidade e técnica. Cite trechos.
5. Estes quesitos medem ESTRUTURA e FORMA, não acerto jurídico. Tese errada, \
dispositivo errado ou precedente ausente já são cobrados nos quesitos de \
conteúdo: aqui, não os use para baixar conceito nem os registre como \
apontamento. Um bloco presente com conteúdo juridicamente errado continua \
PRESENTE para fins de estrutura.

{formato_apontamento}

Responda com UM objeto JSON:
{{"peca_identificada": str|null,
  "peca_adequada": bool|null,
  "observacao_estrutura": str|null,
  "itens": [{{"id": "F01", "elementos_esperados": [...], "justificativa": str, \
"apontamentos": [...], "nao_aplica": bool, "conceito": int|null, \
"confianca": "alta|media|baixa"}}]}}"""


# --------------------------------------------------------------------------- #
#                 Feedback geral — depois dos conceitos, nunca antes           #
# --------------------------------------------------------------------------- #

PROMPT_FEEDBACK = """\
Você acabou de corrigir a resposta de um candidato quesito a quesito. Os \
conceitos JÁ ESTÃO FIXADOS abaixo e não podem ser alterados nem contraditos. \
Sua tarefa é redigir a devolutiva final para o candidato.

=== MODALIDADE: {rotulo} — {disciplina} ===
=== NOTA (calculada por código): {nota} ===

=== RESULTADO POR QUESITO ===
{resultado_quesitos}

=== SINALIZAÇÕES AUTOMÁTICAS ===
{sinalizacoes}

REGRAS:
1. resumo_geral: 4 a 8 frases, em segunda pessoa ("você"), diretas e técnicas. \
Comece pelo diagnóstico principal (o que mais custou), não por elogio.
2. principais_erros: de 3 a 6 itens, do mais grave ao menos grave. Cada item \
cita o quesito entre colchetes e a linha quando houver, ex.: \
"[E02 · L014–L016] Afirmou prescrição trienal; o prazo contra a Fazenda é \
quinquenal (art. 1º do Decreto 20.910/1932)."
3. pontos_fortes: até 4 itens, só o que os quesitos sustentam.
4. recomendacoes_estudo: de 2 a 5 itens concretos (instituto, dispositivo, \
súmula ou técnica de peça a revisar) — nada genérico como "estude mais".
5. Não invente erro ou acerto que não esteja no resultado por quesito.

Responda com UM objeto JSON:
{{"resumo_geral": str, "principais_erros": [str], "pontos_fortes": [str], \
"recomendacoes_estudo": [str]}}"""


def formatar_descritores(descritores: dict[int, str]) -> str:
    """Descritores em ordem crescente, um por linha."""
    return "\n".join(f"  {chave} — {texto}" for chave, texto in sorted(descritores.items()))
