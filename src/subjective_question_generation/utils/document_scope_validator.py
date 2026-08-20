"""
Validador de contenção documental.

Este módulo verifica se perguntas, padrão de resposta e quesitos introduzem
regimes jurídicos fortes que não aparecem no documento-âncora recuperado.
Ele não tenta provar exaustivamente a correção jurídica; seu papel é barrar
os casos mais perigosos: cobrança ampla com fonte estreita.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field
from re import Pattern
from typing import Any

from ..models.rag_references import ReferenciasRAGCollection


@dataclass(frozen=True)
class ScopeIssue:
    """Ocorrência de extrapolação documental."""

    section: str
    label: str
    evidence: str
    severity: str
    reason: str

    def as_dict(self) -> dict:
        return {
            "section": self.section,
            "label": self.label,
            "evidence": self.evidence,
            "severity": self.severity,
            "reason": self.reason,
        }


@dataclass
class DocumentScopeValidationResult:
    """Resultado consolidado da validação de escopo."""

    is_valid: bool = True
    issues: list[ScopeIssue] = field(default_factory=list)

    @property
    def total_issues(self) -> int:
        return len(self.issues)

    @property
    def has_blocking_issues(self) -> bool:
        return any(issue.severity == "bloqueante" for issue in self.issues)

    def add_issue(self, issue: ScopeIssue) -> None:
        self.is_valid = False
        self.issues.append(issue)

    def as_dict(self) -> dict:
        return {
            "is_valid": self.is_valid,
            "total_issues": self.total_issues,
            "has_blocking_issues": self.has_blocking_issues,
            "issues": [issue.as_dict() for issue in self.issues],
        }


def _normalize(text: str) -> str:
    """
    Além de caixa e acento, remove o separador de milhar dos números.

    `_is_supported` compara por substring literal, e o acervo escreve tanto
    "art. 1.009" quanto "art. 1009". Sem esta normalização, uma peça que cita
    corretamente o artigo do CPC é reprovada porque o acórdão o grafa sem o
    ponto — falso positivo bloqueante numa peça sem defeito.
    """
    normalized = unicodedata.normalize("NFKD", text or "")
    without_marks = "".join(char for char in normalized if not unicodedata.combining(char))
    # 1.009 -> 1009, mas 1.9 (que não é milhar) fica intacto.
    sem_milhar = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", without_marks)
    return sem_milhar.lower()


def _compile(pattern: str) -> Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


# Termos que normalmente abrem outro regime jurídico quando não estão no
# documento-base. A lista é intencionalmente conservadora e focada nos padrões
# observados no feedback.
_CONTROLLED_SCOPE_TERMS: list[tuple[str, list[Pattern[str]]]] = [
    (
        "controle concentrado/ações constitucionais",
        [
            _compile(r"\badi(?:s)?\b"),
            _compile(r"\badpf(?:s)?\b"),
            _compile(r"\badc(?:s)?\b"),
            _compile(r"\bado(?:s)?\b"),
            _compile(r"\bacao\s+direta\b"),
        ],
    ),
    (
        "precedente ou tribunal específico",
        [
            _compile(r"\bstf\b"),
            _compile(r"\bstj\b"),
            _compile(r"\btst\b"),
            _compile(r"\bprecedente(?:s)?\b"),
            _compile(r"\bjurisprudencia\s+do\s+(?:stf|stj|tst)\b"),
        ],
    ),
    (
        "emenda constitucional/ADCT",
        [
            _compile(r"\bec(?:s)?\s*\d+"),
            _compile(r"\bemenda(?:s)?\s+constitucional(?:is)?\b"),
            _compile(r"\badct\b"),
        ],
    ),
    (
        "dispositivo normativo externo",
        [
            _compile(r"\bart\.?\s*\d+"),
            _compile(r"\bcodigo\s+civil\b"),
            _compile(r"\bcc\b"),
            _compile(r"\bconstituicao\s+federal\b"),
            _compile(r"\bcf/?88\b"),
            _compile(r"\bresolucao(?:es)?\s+do\s+cnj\b"),
        ],
    ),
    (
        "teoria da ponderação",
        [
            # "ponderar" is also ordinary language used to formulate an oral
            # question. Only an explicit doctrinal invocation opens this
            # controlled scope; otherwise the validator flags the answer for
            # merely repeating the verb used by the prompt.
            _compile(r"\bteoria\s+da\s+ponderacao\b"),
            # Bare "proporcionalidade"/"razoabilidade" were dropped for the same
            # reason the bare verb was, and it took a real measurement to see it:
            # the first blocking issue this gate ever produced (20/08/2026,
            # Direito Civil) fired on "sopesadas para garantir a
            # proporcionalidade da verba indenizatória" — the standard formula
            # for quantum of dano moral under art. 944 CC, not an invocation of
            # constitutional balancing. The anchor was about the very same
            # subject and simply never spells the word.
            #
            # Only the doctrinal pairing opens the scope now: `principio da
            # proporcionalidade` and the canonical three-prong vocabulary, which
            # ordinary damages language does not reach for.
            _compile(r"\bprincipio\s+da\s+(?:proporcionalidade|razoabilidade)\b"),
            _compile(r"\b(?:juizo|teste)\s+de\s+proporcionalidade\b"),
            _compile(r"\bproporcionalidade\s+em\s+sentido\s+estrito\b"),
            _compile(r"\bnecessidade\s+e\s+adequacao\b"),
        ],
    ),
    (
        "responsabilidade estatal",
        [
            _compile(r"\bresponsabilidade\s+civil\s+do\s+estado\b"),
            _compile(r"\bresponsabilidade\s+estatal\b"),
            _compile(r"\bresponsabilidade\s+objetiva\s+do\s+estado\b"),
            _compile(r"\bfazenda\s+publica\b"),
            # `\bprocuradoria\b` saiu daqui. É nome de instituição, não regime
            # jurídico: qualquer caso hipotético que envolva ente público a
            # menciona naturalmente, e inventar o caso é a tarefa. Numa execução
            # real ela sozinha gerou duas reprovações bloqueantes numa questão
            # sem defeito algum.
        ],
    ),
    (
        "terceirização/fiscalização contratual",
        [
            _compile(r"\bterceiriz\w+\b"),
            _compile(r"\bempresa\s+terceirizada\b"),
            _compile(r"\bfiscaliz\w+\b"),
            _compile(r"\bdever\s+de\s+fiscalizar\b"),
            _compile(r"\bculpa\s+in\s+vigilando\b"),
        ],
    ),
    (
        "regresso e excludentes defensivas",
        [
            _compile(r"\bdireito\s+de\s+regresso\b"),
            _compile(r"\bacao\s+regressiva\b"),
            _compile(r"\bculpa\s+exclusiva\b"),
            _compile(r"\bculpa\s+concorrente\b"),
            _compile(r"\bresponsabilidade\s+subsidiaria\b"),
            _compile(r"\bresponsabilidade\s+solidaria\b"),
        ],
    ),
]


def _find_matches(text: str, pattern: Pattern[str]) -> list[str]:
    return [match.group(0).strip() for match in pattern.finditer(text or "")]


def _is_supported(label: str, matches: Iterable[str], support_text: str) -> bool:
    if label in support_text:
        return True
    return any(_normalize(match) in support_text for match in matches)


# Rótulos que NÃO se aplicam a peça processual.
#
# O padrão de resposta de uma peça **é feito** de artigo, prazo e precedente:
# endereçamento, cabimento, tempestividade, prequestionamento. Cobrar "não cite
# dispositivo externo" numa peça é reprovar a peça por ser uma peça.
_ROTULOS_IRRELEVANTES_EM_PECA = frozenset(
    {"dispositivo normativo externo", "precedente ou tribunal específico"}
)


def _section_severity(section: str, tipo_questao: str | None = None) -> str:
    """
    Onde a extrapolação é defeito, e onde é a tarefa sendo executada.

    Em `padrao`, só as **perguntas** bloqueiam: cobrar do candidato um regime
    jurídico que a fonte não sustenta é exatamente o defeito visado — cobrança
    ampla com fonte estreita.

    O `texto_apoio` nunca bloqueia. Ele narra um caso hipotético e precisa de
    personagens, órgãos, prazos e valores que não estão em acórdão nenhum;
    inventar o caso **é a tarefa**.

    ⚠️ Adaptação das subjetivas: em `parecer` e `peca` a "pergunta" é um
    **comando** único ("interponha o recurso cabível...", "opine sobre..."),
    redigido no vocabulário processual da peça pedida. Bloquear ali reprovaria
    toda peça e todo parecer — e reprovação errada é o que ensina a equipe a
    desligar o gate. Nessas modalidades a extrapolação vira aviso, para ser
    medida antes de barrar.
    """
    if not section.startswith("pergunta_"):
        return "warning"

    modalidade = getattr(tipo_questao, "value", tipo_questao)
    if modalidade in ("parecer", "peca"):
        return "warning"
    return "bloqueante"


# Quesitos que descrevem a FORMA do documento, não o seu conteúdo jurídico.
#
# `parecer` e `peca` têm rubricas estruturais — endereçamento, qualificação,
# ementa, relatório, fechamento. Passá-las pelo validador de escopo gera puro
# ruído: "endereçamento" não é regime jurídico que precise de lastro em
# acórdão. Só o quesito temático interessa.
_QUESITOS_ESTRUTURAIS = frozenset(
    {
        "cabecalho", "ementa", "relatorio", "conclusao", "fechamento",
        "enderecamento", "enderecamento cabecalho", "qualificacao",
        "identificacao peca", "pedidos", "valor causa", "protesto provas",
        "peticao interposicao", "razoes recursais", "remessa autos",
        "intimacao contrarrazoes", "retratacao", "tempestividade",
        "respeito margens", "paragrafacao",
    }
)


# Rótulo da issue que registra que NÃO HAVIA material contra o qual validar.
#
# Não é um termo controlado como os demais: é a declaração de que a validação
# não pôde ser feita. Ver a nota em `validar_escopo_documental`.
LABEL_LASTRO_AUSENTE = "lastro_ausente"


def _e_estrutural(nome: str) -> bool:
    chave = _normalize(nome).replace("_", " ").strip()
    return chave in _QUESITOS_ESTRUTURAIS


def _iter_quesito_sections(quesitos_especificos: Iterable[Any]) -> Iterable[tuple[str, str]]:
    """
    Texto avaliável de cada quesito.

    Aceita as DUAS formas: a do serviço oral (`quesito_variavel` + `criterios`
    aninhados) e a deste repositório (`QuesitoPergunta` plano, com `nome` e
    `conceito_0..4`). Sem a segunda, o validador varreria zero quesitos aqui e
    passaria em silêncio — que é pior que reprovar.
    """
    for index, quesito in enumerate(quesitos_especificos or [], 1):
        if hasattr(quesito, "model_dump"):
            data = quesito.model_dump()
        elif isinstance(quesito, dict):
            data = quesito
        else:
            data = {}

        nome = str(data.get("quesito_variavel") or data.get("nome") or "")
        if _e_estrutural(nome):
            continue

        partes = [nome]

        criterios = data.get("criterios") or {}
        if hasattr(criterios, "model_dump"):
            criterios = criterios.model_dump()
        if isinstance(criterios, dict):
            partes.extend(str(value or "") for value in criterios.values())

        # Forma plana deste repositório: conceito_0..4 e nao_aplica.
        partes.extend(
            str(data.get(chave) or "")
            for chave in ("nao_aplica", "conceito_0", "conceito_1", "conceito_2",
                          "conceito_3", "conceito_4")
        )

        yield f"quesito_{index}", "\n".join(p for p in partes if p)


def validar_escopo_documental(
    *,
    texto_apoio: str,
    perguntas: Iterable[str],
    padrao_resposta: str,
    quesitos_especificos: Iterable[Any],
    referencias_rag: ReferenciasRAGCollection | None,
    jurisprudencia: Iterable[Any] | None = None,
    legislacao: Iterable[dict] | None = None,
    tipo_questao: Any = None,
) -> DocumentScopeValidationResult:
    """
    Valida se o output extrapola o conteúdo documental recuperado.

    A validação é propositalmente simples: procura termos jurídicos de alto
    risco no output e confirma se o mesmo termo aparece no material recuperado.

    O lastro é a soma de **todas** as fontes da execução, não só o corpus
    vetorial: os acórdãos trazidos das fontes oficiais e o texto dos
    dispositivos conferidos entram junto. Sem isso, desde que a questão passou
    a nascer do julgado recuperado, o próprio material que a fundamenta seria
    contado como extrapolação — o validador reprovaria justamente a questão
    bem ancorada.
    """
    result = DocumentScopeValidationResult()

    partes = [
        "\n".join(
            str(value or "")
            for value in (
                ref.documento_nome,
                ref.documento_fonte,
                ref.tribunal,
                ref.referencia_caso,
                ref.conteudo_recuperado,
            )
        )
        for ref in (referencias_rag.referencias if referencias_rag else [])
    ]
    partes.extend(
        "\n".join(
            str(value or "")
            for value in (
                getattr(item, "title", ""),
                getattr(item, "tribunal", ""),
                getattr(item, "process_number", ""),
                getattr(item, "evidence_id", ""),
                getattr(item, "full_text", ""),
            )
        )
        for item in (jurisprudencia or [])
    )
    partes.extend(str(norma.get("texto") or "") for norma in (legislacao or []))

    support_text = _normalize("\n".join(partes))
    if not support_text.strip():
        # ⚠️ Sem material recuperado, este validador não tem contra o que
        # comparar — e o retorno anterior (`is_valid=True`, zero issues) era
        # indistinguível de "varreu tudo e não achou extrapolação".
        #
        # Um gate que não mede nada e reporta verde é o pior desfecho
        # possível: ele desaparece do relatório exatamente na execução em que
        # a fonte caiu, que é quando o risco de o modelo completar de memória é
        # MAIOR, não menor. Ausência de dado é registrada como ausência de
        # dado — a mesma decisão do gate de vigência (doc 04 §2).
        #
        # Severidade `warning`, e não `bloqueante`: fonte indisponível é fato
        # de disponibilidade, não defeito da questão. Bloquear aqui reprovaria
        # toda geração feita com as fontes fora do ar — e reprovação errada é o
        # que ensina a equipe a desligar o gate.
        result.add_issue(
            ScopeIssue(
                section="lastro",
                label=LABEL_LASTRO_AUSENTE,
                evidence="",
                severity="warning",
                reason=(
                    "Nenhum material recuperado (corpus, jurisprudência ou "
                    "legislação) nesta geração: não houve contra o que validar "
                    "o escopo documental. A ausência de issues NÃO significa "
                    "ausência de extrapolação."
                ),
            )
        )
        return result

    sections: list[tuple[str, str]] = [("texto_apoio", texto_apoio or "")]
    sections.extend(
        (f"pergunta_{index}", pergunta or "") for index, pergunta in enumerate(perguntas or [], 1)
    )
    sections.append(("padrao_resposta", padrao_resposta or ""))
    sections.extend(_iter_quesito_sections(quesitos_especificos))

    modalidade = getattr(tipo_questao, "value", tipo_questao)

    for section_name, section_text in sections:
        normalized_section = _normalize(section_text)
        if not normalized_section.strip():
            continue

        for label, patterns in _CONTROLLED_SCOPE_TERMS:
            # Numa peça, artigo e precedente no padrão de resposta SÃO a peça,
            # não extrapolação. Ver _ROTULOS_IRRELEVANTES_EM_PECA.
            if modalidade == "peca" and label in _ROTULOS_IRRELEVANTES_EM_PECA:
                continue

            evidence: list[str] = []
            for pattern in patterns:
                evidence.extend(_find_matches(normalized_section, pattern))

            unique_evidence = list(dict.fromkeys(evidence))
            if not unique_evidence:
                continue
            if _is_supported(label, unique_evidence, support_text):
                continue

            result.add_issue(
                ScopeIssue(
                    section=section_name,
                    label=label,
                    evidence=", ".join(unique_evidence[:5]),
                    severity=_section_severity(section_name, tipo_questao),
                    reason=(
                        "Termo ou regime jurídico aparece no output, mas não "
                        "foi encontrado no documento recuperado pelo RAG."
                    ),
                )
            )

    return result
