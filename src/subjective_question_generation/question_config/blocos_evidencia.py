"""
O bloco de evidência que entra nos prompts.

**Esta é a entrega que decide o projeto.** Todo o resto — clientes de fonte,
contrato de evidência, escolha de âncora por autoridade, congelamento,
auditoria — não produz efeito nenhum se o material não entrar no pedido feito
ao modelo. Foi exatamente o que aconteceu no serviço oral por semanas, e a
medição pós-F4 deste repositório registrou o mesmo: **0/7** — sete gerações com
âncora recuperada, nenhuma com os termos dela no texto de apoio.

## Três decisões de desenho

**1. Uma variável só.** Os prompts recebem `bloco_evidencia`, não
`material_ancora` + `contexto_legislacao` + prosa colada. Valores não são
reescaneados por placeholder pelo `str.format`, então uma chave `{` na prosa
não vira `KeyError` na formatação — e a prosa vive num lugar só, em vez de 8
cópias que divergem na primeira correção.

**2. O bloco varia por ETAPA, não só por modalidade.** O que o enunciado deve
esconder é precisamente o que o padrão de resposta deve mostrar. Um bloco único
ou vazaria a tese no enunciado, ou proibiria a tese na resposta.

**3. A âncora chega como O TEMA.** A diferença é de redação e é decisiva:
"material de apoio" o modelo trata como opcional; "o tema vem daqui" ele
obedece.

## O vazamento que a injeção cria

Assim que o serviço oral passou a entregar o acórdão ao gerador, o enunciado
começou a citar tribunal, tese e "repercussão geral" — ou seja, a **entregar a
resposta**. O gate de spoiler, que passava, passou a reprovar todas as
execuções. Três seguidas vazaram; com o bloco anti-spoiler, as duas seguintes
saíram limpas.

Por isso injeção e anti-spoiler são **uma entrega só**: injetar sem proteger o
enunciado troca um defeito por outro.

Ver docs/tranferencia-subjetivas/02-contrato-de-evidencia.md §5 e
03-integracao-langgraph.md §5.
"""

from __future__ import annotations

from typing import Any

# ---------------------------------------------------------------- anti-spoiler

_ANTISPOILER_COMUM = """\
⚠️ O QUE NÃO PODE ATRAVESSAR DO DOCUMENTO-ÂNCORA PARA O ENUNCIADO ⚠️

Você conhece o julgado; o candidato NÃO. O enunciado é o CASO, não a decisão.

Nunca leve para o texto de apoio nem para o comando:
❌ o nome do tribunal ("Supremo Tribunal Federal", "STF", "STJ", "Superior Tribunal de Justiça")
❌ número do processo, do informativo, do tema ou da súmula
❌ o nome do relator ou do órgão julgador
❌ a tese fixada, a conclusão ou o resultado do julgamento
❌ vocabulário do julgado: "repercussão geral", "leading case", "tese firmada",
   "precedente vinculante", "modulação de efeitos", "recurso repetitivo"
❌ expressões de referência: "conforme decidido", "segundo a jurisprudência",
   "de acordo com o entendimento consolidado"

Do julgado você extrai a CONTROVÉRSIA e os FATOS. Reescreva os fatos como
situação hipotética, com nomes fictícios. A tese fica guardada para o padrão
de resposta.

TESTE ANTES DE ENTREGAR: leia o seu texto imaginando que você não conhece o
julgado. Se ainda assim der para deduzir a resposta, reescreva."""

# O que cada modalidade PRECISA declarar, e que o bloco comum poderia sufocar.
#
# Sem esta ressalva, o anti-spoiler proíbe o que a peça e o parecer exigem: uma
# apelação sem sentença e sem data de intimação é irrespondível, e um parecer
# sem a consulta não tem objeto.
_ANTISPOILER_POR_MODALIDADE = {
    "peca": """\

✅ O QUE A PEÇA EXIGE E DEVE APARECER NO ENUNCIADO:
A postura processual é dado do caso, não spoiler. Informe o que for necessário
para a peça ser respondível — decisão ou sentença proferida, seu teor em
termos fáticos, data de intimação ou publicação, fase do processo, valores e
prazos. O que não pode aparecer é a SOLUÇÃO: qual recurso cabe, qual tese
vence, o que o tribunal decidiu.""",
    "parecer": """\

✅ O QUE O PARECER EXIGE E DEVE APARECER NO ENUNCIADO:
A consulta é dado do caso, não spoiler. Informe quem consulta, sobre o que, e
os fatos que motivaram a dúvida. O que não pode aparecer é a RESPOSTA à
consulta, nem a orientação que o parecer deve concluir.""",
}


# ------------------------------------------------------------ regras de citação

_REGRAS_DE_CITACAO = """\
REGRAS DE CITAÇÃO — não negociáveis:
1. Só cite acórdão, súmula, tema ou informativo que apareça no material acima.
2. Só reproduza texto de lei a partir do bloco de legislação verificada. Se o
   dispositivo não estiver lá, cite-o apenas pela identificação, sem
   reproduzir a redação.
3. Dispositivo marcado como REVOGADO não pode servir de fundamento.
4. Norma marcada como NÃO LOCALIZADA não existe — não a cite.
5. Se um ponto não tem lastro no material, trate-o pela regra geral da
   disciplina, sem inventar número de processo, de artigo ou de súmula."""


def _sem_material(etapa: str) -> str:
    """
    O que dizer quando não há âncora.

    Nunca string vazia: vazio é lido pelo modelo como licença para completar de
    memória, que é a origem da citação inventada.
    """
    if etapa in ("texto_apoio", "perguntas"):
        return (
            "=== MATERIAL OFICIAL ===\n"
            "⚠️ Nenhum material oficial foi recuperado nesta execução.\n"
            "Use a base vetorial para escolher o tema, como de praxe.\n"
            "NÃO cite acórdão, súmula, informativo ou número de processo.\n"
            "NÃO invente número de artigo ou de lei."
        )
    return (
        "=== MATERIAL OFICIAL ===\n"
        "⚠️ Nenhum material oficial foi recuperado nesta execução.\n\n"
        + _REGRAS_DE_CITACAO
    )


def _modalidade(tipo_questao: Any) -> str:
    return str(getattr(tipo_questao, "value", tipo_questao) or "")


def bloco_evidencia(
    etapa: str,
    tipo_questao: Any = None,
    tipo_peca: Any = None,
    *,
    material_ancora: str = "",
    contexto_legislacao: str = "",
) -> str:
    """
    Monta o bloco para uma etapa e modalidade.

    Args:
        etapa: "texto_apoio", "perguntas", "padrao_resposta" ou "quesitos".
        material_ancora: o documento-âncora já renderizado.
        contexto_legislacao: vigência e texto consolidado das normas citadas.

    O `tipo_peca` é aceito para simetria com o resto do serviço; hoje a
    distinção que importa é a modalidade.
    """
    ancora = (material_ancora or "").strip()
    legislacao = (contexto_legislacao or "").strip()

    if not ancora and not legislacao:
        return _sem_material(etapa)

    partes: list[str] = []

    # ---- enunciado e comando: a âncora é o tema, e a tese fica escondida ----
    if etapa in ("texto_apoio", "perguntas"):
        if ancora:
            partes += [
                "=== DOCUMENTO-ÂNCORA: O TEMA VEM DAQUI ===",
                ancora,
                "",
                "O sistema já pesquisou as fontes oficiais e selecionou o documento "
                "acima. Identifique nele a CONTROVÉRSIA JURÍDICA CENTRAL e construa "
                "a questão sobre ela. A busca vetorial serve para APROFUNDAR essa "
                "controvérsia, não para escolher outro assunto.",
                "",
                _ANTISPOILER_COMUM + _ANTISPOILER_POR_MODALIDADE.get(_modalidade(tipo_questao), ""),
            ]
        else:
            partes.append(_sem_material(etapa))

    # ---- padrão de resposta: aqui a tese é o que se quer ----
    else:
        if ancora:
            partes += [
                "=== DOCUMENTO-ÂNCORA: FUNDAMENTE A PARTIR DAQUI ===",
                ancora,
                "",
                "Este é o material que sustenta a resposta. Desenvolva a "
                "fundamentação a partir dele — agora a tese, o entendimento e a "
                "identificação do julgado DEVEM aparecer, porque é o espelho de "
                "correção e não o enunciado.",
                "",
            ]
        if legislacao:
            partes += [
                "=== LEGISLAÇÃO VERIFICADA "
                "(vigência apurada no Senado, texto consolidado no Planalto) ===",
                legislacao,
                "",
            ]
        partes.append(_REGRAS_DE_CITACAO)

    return "\n".join(partes)


def bloco_para_prompt(
    etapa: str,
    state: Any,
) -> str:
    """
    Atalho que lê do `FlowState`.

    Existe para que os sítios que montam o dicionário de variáveis não precisem
    conhecer os nomes dos campos — se um deles for renomeado, muda aqui.
    """
    return bloco_evidencia(
        etapa,
        getattr(state, "tipo_questao", None),
        getattr(state, "tipo_peca", None),
        material_ancora=getattr(state, "material_ancora", "") or "",
        contexto_legislacao=getattr(state, "contexto_legislacao", "") or "",
    )
