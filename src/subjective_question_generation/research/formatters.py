"""
Como o material recuperado chega ao prompt.

**Este é o módulo mais importante da migração**, e o mais fácil de subestimar.
Invariantes, política de âncora e escolha de âncora não produzem efeito nenhum
se o material não entrar no pedido feito ao modelo — e foi exatamente isso que
aconteceu no serviço oral por semanas: bundle perfeito, âncora escolhida,
auditoria completa, e o gerador escolhendo o tema por conta própria na base
vetorial. Em duas execuções auditadas, `fontes_jurisprudenciais_usadas` voltou
vazio: a pesquisa era paga e ignorada.

Duas regras de redação, das quais tudo depende:

1. **A âncora chega como o TEMA, não como contexto adicional.** A diferença é
   de palavra e é decisiva: "material de apoio" o modelo trata como opcional;
   "o tema vem daqui" ele obedece.
2. **Falha de fonte nunca vira string vazia.** Vazio é lido como licença para
   completar de memória. O retorno é sempre uma instrução de escopo.

Ver docs/tranferencia-subjetivas/02-contrato-de-evidencia.md §5.
"""

from __future__ import annotations

from ..models.evidence import EvidenceBundle, EvidenceItem

# Teto de palavras da âncora dentro do prompt.
#
# O texto íntegro continua no bundle, que é o que os validadores conferem; aqui
# vale o recorte que o modelo precisa ler para identificar a controvérsia.
#
# Um acórdão do STJ com 2.102 palavras levou uma geração de 48 s para 291 s no
# serviço oral, porque o laço do agente reenvia o prompt a cada volta. Aqui não
# há laço agêntico, mas o mesmo bloco viaja em quatro prompts encadeados — o
# custo é menor e continua real, em tempo e em token de entrada.
MAX_PALAVRAS_ANCORA = 1000

# Instrução, nunca string vazia.
SEM_ANCORA_OFICIAL = (
    "⚠️ NENHUM MATERIAL OFICIAL FOI RECUPERADO NESTA EXECUÇÃO.\n"
    "Use a base vetorial para escolher o tema, como de praxe.\n"
    "NÃO cite acórdão, súmula ou informativo fora do material recuperado.\n"
    "NÃO invente número de processo, de artigo ou de lei."
)


def aviso_fonte(ferramenta: str, alvo: str, motivo: str) -> str:
    """
    Falha de fonte chega ao modelo como instrução, não como vazio.

    Esta é a diferença prática entre um sistema que degrada e um que alucina.
    """
    return (
        f"⚠️ {ferramenta} não retornou material para '{alvo}'.\n"
        f"MOTIVO: {motivo}\n\n"
        "INSTRUÇÕES:\n"
        "1. NÃO cite julgados, súmulas ou dispositivos específicos sobre este ponto.\n"
        "2. Use apenas o material já disponível no contexto desta geração.\n"
        "3. NÃO invente número de processo, de artigo ou de lei."
    )


def formatar_julgados(itens: list[EvidenceItem], consulta: str) -> str:
    """
    Renderiza os julgados com a identificação verificável em primeiro plano.

    Nunca como JSON cru: o modelo precisa ler tribunal, órgão, relator e data
    como texto, porque é isso que ele vai (ou não vai) reproduzir.
    """
    if not itens:
        return SEM_ANCORA_OFICIAL

    linhas = [
        f"JURISPRUDÊNCIA RECUPERADA — consulta: '{consulta}'",
        f"{len(itens)} julgado(s). Cite apenas o que está abaixo.",
        "",
    ]
    for i, item in enumerate(itens, 1):
        linhas.append(f"[{i}] {item.title}")
        identificacao = [
            f"tribunal: {item.tribunal}" if item.tribunal else "",
            f"órgão: {item.judging_body}" if item.judging_body else "",
            f"relator: {item.rapporteur}" if item.rapporteur else "",
            f"julgamento: {item.decision_date}" if item.decision_date else "",
            f"publicação: {item.publication_date}" if item.publication_date else "",
        ]
        identificados = " | ".join(p for p in identificacao if p)
        if identificados:
            linhas.append(f"    {identificados}")
        if item.official_url:
            linhas.append(f"    fonte: {item.official_url}")

        # Ressalva de paradigma: a decisão pode citar o tema sem ser o processo
        # que o fixou. A busca por Tema 1.069 retornou a Rcl 81.227, cujo
        # leading case oficial é o RE 1.212.272 — o modelo pode usar a decisão
        # como apoio, mas não apresentá-la como o julgado que firmou a tese.
        ressalva = (item.metadata or {}).get("citation_caveat")
        if ressalva:
            linhas.append(f"    ⚠️ {ressalva}")

        # Escopo do conteúdo: recorte não é inteiro teor, por mais longo que
        # seja. Dizer isso ao modelo evita que ele o descreva como tal.
        escopo = (item.metadata or {}).get("content_scope")
        if escopo in {"excerpt", "summary", "summary_or_excerpt"}:
            linhas.append(
                "    ⚠️ trecho/ementa — NÃO é o inteiro teor; não o descreva como tal"
            )

        linhas.append(f"    {item.full_text.strip()}")
        linhas.append("")

    return "\n".join(linhas)


def formatar_atestado_de_aderencia(itens: list[EvidenceItem]) -> str:
    """
    Atestado de que cada julgado pertence à matéria e ao tema — **pelo
    conteúdo**, nunca pelas tags.

    Vai antes do material no prompt. Tag de disciplina e tipo ficam de fora do
    cálculo: um chunk cujo título era "Constituição Federal — art. 5º, VI"
    chegou marcado como `tipo=jurisprudencia`.
    """
    coerentes = [i for i in itens if (i.metadata or {}).get("subject_coherence")]
    if not coerentes:
        return ""

    linhas = [
        "ATESTADO DE ADERÊNCIA DOS JULGADOS À MATÉRIA E AO TEMA",
        "(metadados/tags não usados como prova)",
    ]
    for item in coerentes:
        c = item.metadata["subject_coherence"]
        cobertura = c.get("query_coverage")
        partes = [
            f"- {item.evidence_id}: {'CONFIRMADA' if c.get('coherent') else 'REJEITADA'}",
            f"base={c.get('basis', 'texto recuperado')}",
        ]
        if c.get("discipline_terms_matched"):
            partes.append(f"matéria={c['discipline_terms_matched']}")
        if c.get("query_terms_matched"):
            partes.append(f"tema={c['query_terms_matched']}")
        if isinstance(cobertura, (int, float)):
            partes.append(f"cobertura={cobertura:.0%}")
        linhas.append("; ".join(partes))

    return "\n".join(linhas)


def renderizar_ancora(bundle: EvidenceBundle | None) -> str:
    """
    O documento-âncora, pronto para entrar no prompt como **o tema**.

    Guardar a âncora no estado não é integrá-la — é o erro mais caro do projeto
    de origem e o mais fácil de repetir.
    """
    if bundle is None:
        return SEM_ANCORA_OFICIAL

    ancora = bundle.anchor
    if not (ancora.full_text or "").strip():
        return SEM_ANCORA_OFICIAL

    palavras = ancora.full_text.split()
    if len(palavras) > MAX_PALAVRAS_ANCORA:
        recorte = " ".join(palavras[:MAX_PALAVRAS_ANCORA])
        # Cópia efêmera que NÃO pode voltar ao bundle: `model_copy` não
        # revalida, então sem zerar o hash ela carregaria o sha256 do texto
        # íntegro. Um verificador adiante atestaria conteúdo que não
        # corresponde ao hash. O item íntegro segue no bundle.
        ancora = ancora.model_copy(
            update={
                "full_text": f"{recorte}\n[...] ({len(palavras)} palavras no total)",
                "sha256": "",
                "metadata": {**(ancora.metadata or {}), "truncated": True},
            }
        )

    partes = [
        formatar_atestado_de_aderencia([ancora]),
        formatar_julgados([ancora], bundle.research_query),
    ]
    return "\n\n".join(p for p in partes if p)
