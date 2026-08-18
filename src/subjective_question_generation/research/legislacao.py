"""
Composição Senado + Planalto: vigência e texto consolidado de um dispositivo.

As duas fontes se completam e nenhuma basta sozinha:

- o **Senado** responde *"este artigo ainda vale?"* — ele publica o grafo de
  alterações e revogações por dispositivo, mas **não serve texto normativo**
  (`GET /legislacao/LEI/8112/1990` devolve 738 KB sem um caractere de lei);
- o **Planalto** responde *"qual é o texto dele hoje?"* — publica a versão
  consolidada, já com as alterações incorporadas, mas **não diz o que foi
  revogado**.

**A falha de uma não anula a outra.** Saber que o artigo está revogado já é
resposta útil sem o texto, e o texto sem a vigência também. Mas se as duas
falharem, o retorno é aviso de fonte indisponível — devolver ficha vazia com
"✓" convidaria o modelo a citar uma lei que não existe.

Portado do `oral_question_generation`, onde isto vivia em
`tools/legal_sources_tools.py`. Aquele arquivo é acoplado ao CrewAI; aqui o
conteúdo vira utilitário chamado por um nó do grafo, conforme
docs/tranferencia-subjetivas/03-integracao-langgraph.md §1.

Diferença deliberada em relação à origem: os clientes são **injetados** em vez
de criados a cada chamada. Uma geração cita várias normas, e abrir um par de
conexões por citação desperdiça handshake e impede o circuit breaker de
acumular histórico entre elas.
"""

from __future__ import annotations

from typing import Any

from ..tools.exceptions import SourceEmptyError, SourceError
from .sources.planalto import PlanaltoClient
from .sources.senado_legis import (
    CitacaoNorma,
    SenadoLegisClient,
    extrair_citacoes_de_norma,
    resolver_citacao,
)

# Teto do texto devolvido quando não há artigo específico. A Constituição
# inteira não cabe num prompt, e o que interessa é o dispositivo.
MAX_CHARS_TEXTO_INTEGRAL = 4000

# Quantas alterações listar por dispositivo.
MAX_ALTERACOES_LISTADAS = 6


def _normalizar_alvo(artigo: str | None, citacao: CitacaoNorma) -> str | None:
    """
    Extrai o número do artigo de formas como "art. 37", "Art 37", "37".

    O `lstrip` remove os caracteres de "art." em qualquer caixa; sobra o número.
    """
    bruto = (artigo or citacao.artigo or "").strip()
    return bruto.lstrip("aArRtT. ") or None


async def consultar_legislacao(
    senado: SenadoLegisClient,
    planalto: PlanaltoClient,
    referencia: str,
    artigo: str = "",
) -> dict[str, Any]:
    """
    Apura vigência e texto de um dispositivo, compondo as duas fontes.

    Nunca levanta por falha de fonte: o que cada uma não conseguiu responder
    fica registrado em `erro_vigencia` / `erro_texto`. Levanta apenas quando a
    referência não identifica norma alguma — aí não há o que consultar.
    """
    citacao = resolver_citacao(referencia)
    if citacao is None:
        achadas = extrair_citacoes_de_norma(referencia, limite=1)
        citacao = achadas[0] if achadas else None
    if citacao is None:
        raise SourceEmptyError("legislação", referencia)

    alvo = _normalizar_alvo(artigo, citacao)

    dados: dict[str, Any] = {
        "norma": str(citacao),
        "artigo": alvo,
        "referencia": referencia,
        # A identificação estrutural fica na ficha porque o validador de
        # citações precisa casar "Lei nº 9.868/1999" com esta norma sem
        # depender do nome por extenso, que o Senado escreve à sua maneira
        # ("Lei nº 9.868 de 10/11/1999").
        "sigla": citacao.sigla,
        "numero": citacao.numero,
        "ano": citacao.ano,
        "situacao": None,
        "revogado": None,
        "texto_obtido": False,
    }

    try:
        norma = await senado.detalhar(citacao)
        dados["norma"] = norma.nome
        dados["ementa"] = norma.ementa
        dados["urn"] = norma.urn
        dados["url_oficial"] = norma.url_oficial

        if alvo:
            status = norma.status_do_artigo(alvo)
            dados["situacao"] = status.situacao
            dados["revogado"] = status.revogado
            dados["alterado_ou_parcial"] = status.revogado_parcialmente or status.alterado
            # A mesma norma alteradora aparece uma vez por dispositivo
            # atingido; sem deduplicar, o art. 37 da CF lista a EC 19 quatro
            # vezes e a lista deixa de informar.
            dados["alteracoes"] = sorted(
                {f"{a.efeito} — {a.norma_posterior}" for a in status.alteracoes}
            )
    except SourceError as e:
        dados["erro_vigencia"] = e.detail or str(e)

    try:
        texto = await planalto.obter_texto(citacao)
        dados["url_texto"] = texto.url
        dados["texto"] = (
            texto.artigo(alvo) if alvo else texto.texto[:MAX_CHARS_TEXTO_INTEGRAL]
        )
        dados["texto_obtido"] = bool(dados["texto"])
        if alvo and not dados["texto"]:
            dados["erro_texto"] = f"art. {alvo} não localizado no texto consolidado"
    except SourceError as e:
        dados["erro_texto"] = e.detail or str(e)

    return dados


def formatar_norma(dados: dict[str, Any]) -> str:
    """
    Renderiza vigência e texto numa resposta só, pronta para o prompt.

    Quando **nenhuma** das duas fontes respondeu, devolve instrução de escopo em
    vez de ficha vazia: vazio é lido pelo modelo como licença para completar de
    memória.
    """
    if not dados.get("situacao") and not dados.get("texto"):
        motivos = " · ".join(
            m for m in (dados.get("erro_vigencia"), dados.get("erro_texto")) if m
        )
        return (
            f"⚠️ {dados['norma']} — não foi possível apurar vigência nem obter texto.\n"
            f"MOTIVO: {motivos or 'fonte indisponível'}\n\n"
            "INSTRUÇÕES:\n"
            "1. NÃO reproduza a redação deste dispositivo de memória.\n"
            "2. Cite-o apenas pela identificação, sem transcrever.\n"
            "3. NÃO afirme que está vigente nem que foi revogado."
        )

    linhas = [
        f"LEGISLAÇÃO — {dados['norma']}",
        f"ementa: {dados.get('ementa') or '(não informada)'}",
        f"URN oficial: {dados.get('urn') or '(não informada)'}",
        "",
    ]

    situacao = dados.get("situacao")
    if situacao:
        marca = (
            "🚫" if dados.get("revogado")
            else ("⚠️" if dados.get("alterado_ou_parcial") else "✅")
        )
        linhas.append(f"VIGÊNCIA (Senado Federal) {marca} art. {dados['artigo']}: {situacao}")
        for nota in dados.get("alteracoes", [])[:MAX_ALTERACOES_LISTADAS]:
            linhas.append(f"    · {nota}")
        linhas.append("")

    texto = dados.get("texto")
    if texto:
        linhas += [
            f"TEXTO CONSOLIDADO (Planalto) — art. {dados['artigo']}",
            texto,
            "",
            f"fonte do texto: {dados.get('url_texto')}",
        ]
    elif dados.get("erro_texto"):
        linhas += [
            f"TEXTO CONSOLIDADO: indisponível — {dados['erro_texto']}",
            "Não reproduza o dispositivo de memória; cite-o apenas pela identificação.",
        ]

    if dados.get("revogado"):
        linhas += [
            "",
            "ATENÇÃO: dispositivo REVOGADO. Não pode servir de fundamento. "
            "Use a norma que o sucedeu ou escolha outro dispositivo.",
        ]

    return "\n".join(linhas)
