"""
Prompt da explicação didática do espelho (peça e parecer).

A etapa lê o padrão de resposta já gerado e escreve, para o candidato, uma
explicação ponto a ponto: o que cada parte faz, por que está ali, qual o
fundamento legal, como responde ao comando e onde os candidatos costumam errar.

## Decisões de desenho

**1. Um módulo só para peça e parecer.** A explicação segue o espelho, não a
modalidade: o formato de saída, as regras de citação e o uso das ferramentas
são os mesmos. O que muda é o roteiro estrutural (partes de uma apelação versus
partes de um parecer), e isso cabe num dicionário de orientações. Oito cópias
do mesmo prompt divergiriam na primeira correção.

**2. Concatenação, não `str.format`.** O material pesquisado, o espelho e o
texto de apoio contêm `{` e `}`. Um `PromptTemplate` ou `str.format` sobre esse
conteúdo quebra com `KeyError` ou exige escapar tudo. Aqui os valores entram
por concatenação e f-strings, sem reinterpretação de placeholder.

**3. Jurisprudência só do material.** A legislação tem verificação (bloco de
legislação verificada e a ferramenta oficial); a jurisprudência não tem. Número
de processo, súmula, tema ou informativo que não esteja no material é a origem
clássica da citação inventada — por isso a ferramenta de busca serve para
aprofundar conceito, nunca para "achar um precedente" a citar.

**4. Texto puro, sem Markdown.** A plataforma exibe o campo como está, então a
organização vem só do texto: títulos de seção em maiúsculas numa linha própria,
partes numeradas, rótulos com dois-pontos e parágrafos separados por linha em
branco. O que o modelo ainda escrever de marcação é removido na etapa.
"""

from __future__ import annotations

from typing import Any

NOME_FERRAMENTA_LEI = "consultar_legislacao_oficial"
NOME_FERRAMENTA_BASE = "buscar_base_juridica"

# ------------------------------------------------------- roteiros estruturais

# Orientação do que explicar em cada tipo de peça. Dispositivos aparecem só pela
# identificação: a redação só pode vir do bloco verificado ou das ferramentas.
_ORIENTACAO_PECA_COMUM = """\
Roteiro estrutural de uma PEÇA PROCESSUAL — explique cada parte que o espelho contiver:
- Endereçamento: a quem a peça se dirige e por quê (competência, juízo a quo ou ad quem).
- Qualificação e cabimento: quem atua, em nome de quem, e por que esta é a peça adequada.
- Tempestividade e preparo, quando houver: prazo, forma de contagem e prerrogativas da
  Fazenda Pública (prazo em dobro, dispensa de preparo), se for o caso do espelho.
- Preliminares e prejudiciais: cada uma em seu próprio tópico.
- Mérito: um tópico para CADA tese, na ordem do espelho.
- Pedidos: o que se pede, em que ordem (principal, subsidiário) e por que cada pedido
  decorre de uma tese desenvolvida antes.
- Fechamento: elementos formais e por que importam na correção."""

_ORIENTACAO_POR_PECA = {
    "peticao_inicial": """\
Pontos próprios da PETIÇÃO INICIAL: requisitos dos arts. 319 e 320 do CPC (o que cada
um exige e o que acontece se faltar — emenda ou indeferimento), causa de pedir próxima
e remota, coerência entre fundamentos e pedidos, pedidos certos e determinados, tutela
provisória quando o espelho a requerer, e valor da causa.""",
    "contestacao": """\
Pontos próprios da CONTESTAÇÃO: princípio da eventualidade (concentração da defesa),
preliminares do art. 337 do CPC na ordem em que o espelho as arguir, prejudiciais de
mérito, ônus da impugnação especificada dos fatos e o risco da presunção de veracidade,
e reconvenção quando o espelho a apresentar.""",
    "apelacao": """\
Pontos próprios da APELAÇÃO: divisão entre petição de interposição (juízo a quo) e
razões (tribunal); cabimento (art. 1.009 do CPC); tempestividade em 15 dias úteis e a
contagem aplicável ao caso; preparo ou sua dispensa; efeito devolutivo e efeito
suspensivo (regra e exceções do art. 1.012 do CPC); distinção entre error in procedendo
(pedido de anulação) e error in judicando (pedido de reforma).""",
    "agravo_instrumento": """\
Pontos próprios do AGRAVO DE INSTRUMENTO: interposição direta no tribunal; cabimento
pelo rol do art. 1.015 do CPC e a discussão sobre sua taxatividade mitigada (identifique
o precedente por número SOMENTE se ele constar do material); formação do instrumento e
peças obrigatórias; prazo; pedido de efeito suspensivo ou de antecipação da tutela
recursal e seus requisitos.""",
    "recurso_especial": """\
Pontos próprios do RECURSO ESPECIAL: hipóteses de cabimento do art. 105, III, da CF;
esgotamento das instâncias ordinárias; prequestionamento; demonstração da relevância
da questão federal, se o espelho tratar dela; vedação ao reexame de fatos e provas;
demonstração analítica de dissídio, quando houver. Súmulas e temas só pelo número se
constarem do material.""",
    "recurso_extraordinario": """\
Pontos próprios do RECURSO EXTRAORDINÁRIO: hipóteses de cabimento do art. 102, III, da
CF; ofensa direta (não reflexa) à Constituição; prequestionamento; preliminar formal e
fundamentada de repercussão geral; vedação ao reexame de fatos e provas. Súmulas e temas
só pelo número se constarem do material.""",
}

_ORIENTACAO_PARECER = """\
Roteiro estrutural de um PARECER JURÍDICO — explique cada parte que o espelho contiver:
- Ementa: por que ela antecipa as conclusões e como deve ser redigida.
- Relatório: os fatos relevantes e a delimitação da consulta (quem consulta e sobre o quê).
- Fundamentação: um tópico para CADA questão da consulta, na ordem do espelho — a
  controvérsia, as posições possíveis e por que o espelho adotou a sua.
- Conclusão: objetiva, respondendo a cada quesito, com a orientação prática ao consulente.
- Ressalvas: limites do parecer, dependência de fatos ou de análise posterior.
Lembre ao candidato que o parecer é atuação consultiva, não judicial."""


_ROTULO_PECA = {
    "peticao_inicial": "PETIÇÃO INICIAL",
    "contestacao": "CONTESTAÇÃO",
    "apelacao": "APELAÇÃO",
    "agravo_instrumento": "AGRAVO DE INSTRUMENTO",
    "recurso_especial": "RECURSO ESPECIAL",
    "recurso_extraordinario": "RECURSO EXTRAORDINÁRIO",
}


def _valor(x: Any) -> str:
    """Normaliza enum ou string para o valor textual."""
    return str(getattr(x, "value", x) or "").strip()


def _orientacao_modalidade(tipo_questao: str, tipo_peca: str) -> str:
    if tipo_questao == "parecer":
        return _ORIENTACAO_PARECER
    especifica = _ORIENTACAO_POR_PECA.get(tipo_peca, "")
    return _ORIENTACAO_PECA_COMUM + ("\n\n" + especifica if especifica else "")


def _nome_modalidade(tipo_questao: str, tipo_peca: str) -> str:
    if tipo_questao == "parecer":
        return "PARECER JURÍDICO"
    if tipo_peca:
        rotulo = _ROTULO_PECA.get(tipo_peca, tipo_peca.replace("_", " ").upper())
        return "PEÇA PROCESSUAL (" + rotulo + ")"
    return "PEÇA PROCESSUAL"


def _perguntas_numeradas(perguntas: list[str]) -> str:
    itens = [p.strip() for p in (perguntas or []) if p and p.strip()]
    if not itens:
        return "(sem comando separado — o comando está no texto de apoio)"
    return "\n\n".join(f"{i}. {p}" for i, p in enumerate(itens, start=1))


# ------------------------------------------------------- regras fixas do prompt

_REGRAS_FERRAMENTAS = f"""\
=== USO DAS FERRAMENTAS ===
Você tem duas ferramentas. Antes de escrever, liste mentalmente os dispositivos legais
centrais de cada tópico do espelho (inclusive os que o espelho só menciona por número ou
por tema, e o fundamento constitucional ou processual de cabimento, prazo e competência).
Para cada dispositivo central que NÃO esteja no bloco de LEGISLAÇÃO VERIFICADA, consulte a
ferramenta de legislação — várias chamadas na mesma rodada são permitidas. Priorize os
dispositivos que sustentam a conclusão; não consulte dispositivos periféricos.

- {NOME_FERRAMENTA_LEI}(referencia, artigo): vigência (Senado) e texto consolidado
  (Planalto) de uma norma federal. Ex.: referencia="Lei 8.429/1992", artigo="10".
  Chame SOMENTE quando a explicação precisar da redação de um dispositivo que NÃO está
  no bloco de LEGISLAÇÃO VERIFICADA. O texto que ela devolver conta como verificado.
- {NOME_FERRAMENTA_BASE}(consulta): busca semântica na base jurídica curada da
  disciplina. Chame SOMENTE para aprofundar um conceito que o material não cobre.

Proibições:
- NUNCA use as ferramentas para procurar número de processo, súmula, tema ou informativo
  a citar. Jurisprudência só entra se estiver no material pesquisado acima.
- Não repita consulta já feita nem consulte o que já está no bloco de evidência.
- Se a ferramenta não encontrar o dispositivo, cite-o só pela identificação, sem redação.
- Quando já tiver o necessário, pare de chamar ferramentas e escreva a explicação."""

_FORMATO_SAIDA = """\
=== FORMATO OBRIGATÓRIO DA EXPLICAÇÃO (texto puro, português do Brasil) ===
A explicação será exibida exatamente como você a escrever, sem interpretação de nenhuma
marcação. Escreva em TEXTO PURO: NÃO use Markdown nem qualquer outra marcação — nada de #
para títulos, nada de **, __, * ou _ para ênfase, nada de crases, de ">" no início da
linha, de links no formato [texto](url), de tabelas com "|" nem de listas com "- " ou "* ".
Organize apenas pelo próprio texto:
- cada título de seção numa linha própria, em MAIÚSCULAS, sem pontuação;
- cada parte do espelho numa linha própria, numerada ("1. Endereçamento");
- rótulos simples seguidos de dois-pontos ("Por que: ...");
- parágrafos separados por uma linha em branco.

Use exatamente estas quatro seções, nesta ordem:

VISÃO GERAL
A controvérsia do caso, a solução adotada pelo espelho e por que ela é a correta.

EXPLICAÇÃO PONTO A PONTO
Siga a ORDEM do espelho. Cada parte ou tópico do espelho começa numa linha própria,
numerada na ordem ("1. Endereçamento", "2. Cabimento", ...). Em cada um, use estes
rótulos, nesta ordem, cada um abrindo um parágrafo:
O que o espelho diz: síntese fiel do trecho.
Por que: o raciocínio jurídico e a função daquela parte na peça ou no parecer.
Fundamento legal: dispositivo identificado e, quando disponível no bloco de legislação
verificada ou no retorno da ferramenta, o trecho da redação entre aspas.
Jurisprudência: só julgados, súmulas ou temas que estejam no material pesquisado. Se não
houver, OMITA este rótulo.
Erros comuns: onde os candidatos costumam perder pontos naquele tópico.

CORRESPONDÊNCIA COM O ENUNCIADO
Para cada comando ou item do enunciado — (a), (b), (c)... ou cada pergunta numerada —,
um parágrafo iniciado pela identificação do comando, indicando em que parte do espelho
ele é respondido e o que o examinador espera ver.

FONTES UTILIZADAS
As normas e os itens do material efetivamente usados, um por linha e sem marcador,
cada um seguido da origem entre colchetes: [legislação verificada], [consulta à
ferramenta] ou [material pesquisado].

Esqueleto (só a forma; o conteúdo e a quantidade de partes vêm do espelho):

VISÃO GERAL

Parágrafos da visão geral.

EXPLICAÇÃO PONTO A PONTO

1. Endereçamento

O que o espelho diz: ...

Por que: ...

Fundamento legal: ...

Erros comuns: ...

2. Cabimento

O que o espelho diz: ...

CORRESPONDÊNCIA COM O ENUNCIADO

(a) ...

FONTES UTILIZADAS

Lei 13.105/2015, art. 1.009 [legislação verificada]"""

_DIRETRIZES = f"""\
=== DIRETRIZES ===
1. Seja muito descritivo e didático, falando com o candidato, com precisão técnica e o
   máximo de conhecimento jurídico confiável. EXTENSÃO MÍNIMA: 1.500 palavras (ideal até
   3.000). Em cada tópico, o "Por que" tem pelo menos dois parágrafos: o instituto
   jurídico (conceito, requisitos, natureza) e a aplicação aos fatos do caso. Sempre que
   houver dispositivo aplicável, o "Fundamento legal" é obrigatório no tópico.
2. Texto de lei só pode ser transcrito a partir do bloco de legislação verificada ou do
   retorno de {NOME_FERRAMENTA_LEI}. Fora disso, cite o dispositivo apenas pela identificação.
3. Jurisprudência só do material pesquisado. NÃO invente número de processo, súmula,
   tema, informativo nem número de artigo. Ponto sem lastro: explique pela doutrina geral
   da disciplina, sem citação numérica.
4. Não contradiga o espelho. Se ele parecer conter um erro — por exemplo, fundamento em
   norma marcada como REVOGADA ou NÃO LOCALIZADA no bloco verificado —, aponte-o numa
   nota "⚠️ Atenção:" no tópico correspondente, em vez de corrigi-lo em silêncio.
5. Não acrescente fatos que não estejam no texto de apoio.
6. Entregue SOMENTE a explicação em texto puro, começando pela linha "VISÃO GERAL". Nada
   de preâmbulos ("Claro, aqui está...", "Segue a explicação..."), nem comentários finais."""


def montar_prompt_explicacao(
    *,
    tipo_questao: Any,
    tipo_peca: Any,
    disciplina: str,
    texto_apoio: str,
    perguntas: list[str],
    padrao_resposta: str,
    bloco_evidencia: str,
) -> str:
    """
    Monta o prompt da explicação do espelho.

    Todo conteúdo dinâmico entra por concatenação: nenhum valor passa por
    `str.format`, então chaves no material não quebram a montagem.
    """
    modalidade = _valor(tipo_questao) or "peca"
    peca = _valor(tipo_peca) if modalidade == "peca" else ""
    nome = _nome_modalidade(modalidade, peca)

    partes = [
        "Você é professor de cursos preparatórios para concursos da advocacia pública "
        "(PGE/AGU) e corrige provas de " + nome + " em " + (disciplina or "Direito") + ".",
        "",
        "Sua tarefa: explicar ao candidato, ponto a ponto, o ESPELHO DE CORREÇÃO abaixo — "
        "o que cada parte faz, por que está ali, qual o fundamento legal, como responde a "
        "cada comando do enunciado e quais são os erros mais comuns.",
        "",
        "=== ENUNCIADO: TEXTO DE APOIO ===",
        (texto_apoio or "").strip(),
        "",
        "=== ENUNCIADO: COMANDO(S) ===",
        _perguntas_numeradas(perguntas),
        "",
        "=== ESPELHO DE CORREÇÃO (padrão de resposta) ===",
        (padrao_resposta or "").strip(),
        "",
        (bloco_evidencia or "").strip(),
        "",
        _REGRAS_FERRAMENTAS,
        "",
        "=== ROTEIRO ESTRUTURAL DA MODALIDADE ===",
        _orientacao_modalidade(modalidade, peca),
        "Use o roteiro como orientação do QUE explicar; a ordem é a do espelho, e só "
        "explique partes que o espelho efetivamente contenha (ou cuja ausência seja um "
        "erro que mereça nota).",
        "",
        _FORMATO_SAIDA,
        "",
        _DIRETRIZES,
    ]
    return "\n".join(partes)


INSTRUCAO_FECHAMENTO = (
    "O limite de consultas às ferramentas foi atingido. NÃO chame mais ferramentas.\n"
    "Escreva agora a explicação final com o que você já tem, em TEXTO PURO, sem nenhuma "
    "marcação Markdown (sem #, **, __, *, crases, >, links, tabelas nem listas com - ou *). "
    'Comece pela linha "VISÃO GERAL" e siga as seções "EXPLICAÇÃO PONTO A PONTO" (cada '
    'parte do espelho numa linha numerada, na ordem dele, com os rótulos "O que o espelho '
    'diz:", "Por que:", "Fundamento legal:", "Jurisprudência:" e "Erros comuns:"), '
    '"CORRESPONDÊNCIA COM O ENUNCIADO" e "FONTES UTILIZADAS" — cada título numa linha '
    "própria, em maiúsculas, e parágrafos separados por linha em branco.\n"
    "Lembre: texto de lei só do bloco verificado ou do retorno das ferramentas; "
    "jurisprudência só do material pesquisado; nenhum número inventado; sem preâmbulo."
)
