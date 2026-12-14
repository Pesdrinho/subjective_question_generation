"""
Cliente dos Dados Abertos do STJ.

O portal roda CKAN e publica **dumps mensais**, não uma API de consulta: para
cada órgão julgador há um dataset de "espelhos de acórdãos" com um arquivo JSON
por mês. A busca, portanto, é local — baixa-se o período e filtra-se em memória.

Cada espelho traz ementa, decisão, número do processo, número de registro,
relator, órgão julgador e data. É material oficial e completo o bastante para
`authority_level="official_primary"`: a mediana medida no acervo é de ~314
palavras por acórdão, contra ~85 dos chunks do corpus próprio.

O dataset de íntegras (`integras-...`) publica o inteiro teor em ZIP e é o
próximo passo natural quando o volume por acórdão precisar ser maior.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from datetime import date, datetime
from typing import Any

from ...models.evidence import EvidenceItem
from ...tools.exceptions import SourceEmptyError
from .base import FonteOficial

BASE_CKAN = "https://dadosabertos.web.stj.jus.br/api/3/action"

# Um dataset por órgão julgador.
DATASETS_ESPELHOS = {
    "CORTE ESPECIAL": "espelhos-de-acordaos-corte-especial",
    "PRIMEIRA SECAO": "espelhos-de-acordaos-primeira-secao",
    "SEGUNDA SECAO": "espelhos-de-acordaos-segunda-secao",
    "TERCEIRA SECAO": "espelhos-de-acordaos-terceira-secao",
    "PRIMEIRA TURMA": "espelhos-de-acordaos-primeira-turma",
    "SEGUNDA TURMA": "espelhos-de-acordaos-segunda-turma",
    "TERCEIRA TURMA": "espelhos-de-acordaos-terceira-turma",
    "QUARTA TURMA": "espelhos-de-acordaos-quarta-turma",
    "QUINTA TURMA": "espelhos-de-acordaos-quinta-turma",
    "SEXTA TURMA": "espelhos-de-acordaos-sexta-turma",
}

DATASET_INTEGRAS = "integras-de-decisoes-terminativas-e-acordaos-do-diario-da-justica"

# Órgão(s) consultado(s) por disciplina, segundo a competência regimental do
# STJ: Segunda Seção (3ª e 4ª Turmas) julga direito privado; Terceira Seção
# (5ª e 6ª Turmas), matéria penal; Primeira Seção (1ª e 2ª Turmas), direito
# público. Consultam-se as duas Turmas de cada área: são elas que concentram
# o volume (~3 a 4,5 mil acórdãos por mês cada), enquanto o dump da Seção é
# pequeno (~300) e quase só de agravos em embargos de divergência e conflitos.
# O que não está aqui (Trabalho, Eleitoral, Internacional) fica na Corte
# Especial — que, para o resto, era o problema: o dump dela é dominado por
# ação penal originária e devolveu AÇÃO PENAL para uma apelação cível.
_TURMAS_PRIVADO = ("TERCEIRA TURMA", "QUARTA TURMA")
_TURMAS_PENAL = ("QUINTA TURMA", "SEXTA TURMA")
_TURMAS_PUBLICO = ("PRIMEIRA TURMA", "SEGUNDA TURMA")

ORGAOS_POR_DISCIPLINA: dict[str, tuple[str, ...]] = {
    "Direito Civil": _TURMAS_PRIVADO,
    "Direito Processual Civil": _TURMAS_PRIVADO,
    "Direito Empresarial": _TURMAS_PRIVADO,
    "Direito Penal": _TURMAS_PENAL,
    "Direito Processual Penal": _TURMAS_PENAL,
    "Direito Constitucional": _TURMAS_PUBLICO,
    "Direito Administrativo": _TURMAS_PUBLICO,
    "Direito Tributário": _TURMAS_PUBLICO,
    "Direito Financeiro": _TURMAS_PUBLICO,
    "Direito Ambiental": _TURMAS_PUBLICO,
    "Direito Previdenciário": _TURMAS_PUBLICO,
    "Direito da Seguridade Social": _TURMAS_PUBLICO,
    "Direito Urbanístico": _TURMAS_PUBLICO,
    "Direito Econômico": _TURMAS_PUBLICO,
    "Direito Agrário": _TURMAS_PUBLICO,
    "Direitos Difusos e Coletivos": _TURMAS_PUBLICO,
}

ORGAO_PADRAO = "CORTE ESPECIAL"

DISCIPLINAS_PENAIS = frozenset({"Direito Penal", "Direito Processual Penal"})

# Classes processuais exclusivamente criminais. Habeas corpus fica de fora de
# propósito: nas Turmas de direito privado ele aparece contra prisão civil por
# dívida alimentar — matéria cível legítima.
_CLASSE_PENAL = re.compile(
    r"\b(acao\s+penal|inquerito|revisao\s+criminal|queixa\W+crime|apn|inq|rvcr)\b"
)


def orgaos_stj_para_disciplina(discipline: str | None) -> tuple[str, ...]:
    """Órgão(s) julgador(es) do STJ competente(s) para a disciplina."""
    return ORGAOS_POR_DISCIPLINA.get((discipline or "").strip(), (ORGAO_PADRAO,))


def classe_penal(espelho: dict[str, Any]) -> bool:
    """A classe do acórdão é de matéria criminal (ação penal, inquérito...)."""
    classe = _sem_acento(
        f"{espelho.get('descricaoClasse') or ''} {espelho.get('siglaClasse') or ''}"
    )
    return _CLASSE_PENAL.search(classe) is not None


def _incoerente_com_disciplina(espelho: dict[str, Any], discipline: str | None) -> bool:
    """
    Acórdão de classe criminal pedido para disciplina não penal.

    Regra mínima e determinística. `assess_judgment_coherence` não resolve
    sozinha: medida no caso real, aprova a AP 985 para Direito Civil, porque o
    inteiro teor de uma ação penal longa cita "dano moral", "contrato", "posse".
    """
    return bool(discipline) and discipline not in DISCIPLINAS_PENAIS and classe_penal(espelho)


def _sem_acento(texto: str) -> str:
    """
    Minúscula sem acento, dos DOIS lados da comparação.

    A busca fazia apenas `lower()`. O acervo do STJ é redigido em caixa alta
    com acento ("PRESCRIÇÃO", "CONTRATO BANCÁRIO"), e uma consulta escrita sem
    acento — que é como o modelo frequentemente a formula — não casava nada.
    Medido em 18/08/2026: "prescricao tributaria credito" achou 0 de 6 meses,
    e "contrato bancario juros", 1 de 6.

    O cliente da jurisprudencias.ai já normalizava assim; este não.
    """
    decomposto = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in decomposto if not unicodedata.combining(c)).lower()


def _contem_palavra(corpo: str, palavra: str) -> bool:
    """Palavra inteira: "dano" não casa "danos", "exame" não casa "examedo"."""
    return re.search(rf"\b{re.escape(palavra)}\b", corpo) is not None


def _para_data(valor: Any) -> date | None:
    """Converte o `YYYYMMDD` usado pelo STJ."""
    texto = str(valor or "").strip()
    if not re.fullmatch(r"\d{8}", texto):
        return None
    try:
        return datetime.strptime(texto, "%Y%m%d").date()
    except ValueError:
        return None


def _texto_do_acordao(espelho: dict[str, Any]) -> str:
    """
    Concatena as partes que constituem fundamento.

    Ementa, decisão e tese jurídica são o que se pode citar. Campos auxiliares
    (notas, termos) ficam de fora: são apoio de indexação, não fundamento.
    """
    partes = []
    for campo, rotulo in (
        ("ementa", "EMENTA"),
        ("teseJuridica", "TESE JURÍDICA"),
        ("decisao", "DECISÃO"),
    ):
        valor = (espelho.get(campo) or "").strip()
        if valor:
            partes.append(f"{rotulo}:\n{valor}")
    return "\n\n".join(partes)


def espelho_para_evidencia(espelho: dict[str, Any], discipline: str | None = None) -> EvidenceItem:
    """
    Converte um espelho do STJ em `EvidenceItem`.

    Nasce como `official_primary` + `content_verified` porque vem do portal
    oficial já com o texto e com os dados que permitem conferir a identidade do
    julgado — número do processo, registro, órgão e data.
    """
    numero_registro = str(espelho.get("numeroRegistro") or "").strip()
    numero_processo = str(espelho.get("numeroProcesso") or "").strip()
    identificador = numero_registro or numero_processo or str(espelho.get("id") or "")

    texto = _texto_do_acordao(espelho)
    classe = (espelho.get("descricaoClasse") or espelho.get("siglaClasse") or "").strip()
    titulo = f"{classe} {numero_processo}".strip() or identificador

    return EvidenceItem(
        evidence_id=f"STJ:{identificador}",
        source_type="judgment",
        authority_level="official_primary",
        verification_status="content_verified" if texto else "discovered",
        title=titulo,
        full_text=texto,
        official_url=(
            f"https://scon.stj.jus.br/SCON/pesquisar.jsp?b=ACOR&livre={numero_registro}"
            if numero_registro
            else "https://dadosabertos.web.stj.jus.br/"
        ),
        tribunal="STJ",
        process_number=numero_processo or None,
        decision_date=_para_data(espelho.get("dataDecisao")),
        judging_body=(espelho.get("nomeOrgaoJulgador") or "").strip() or None,
        rapporteur=(espelho.get("ministroRelator") or "").strip() or None,
        discipline=discipline,
        metadata={
            "numero_registro": numero_registro,
            "sigla_classe": espelho.get("siglaClasse"),
            "data_publicacao": espelho.get("dataPublicacao"),
            "referencias_legislativas": espelho.get("referenciasLegislativas"),
            "jurisprudencia_citada": espelho.get("jurisprudenciaCitada"),
            "tema": espelho.get("tema"),
            "fonte": "stj_dados_abertos",
        },
    )


class STJOpenDataClient(FonteOficial):
    """Consulta os espelhos de acórdãos do STJ."""

    nome = "STJ Dados Abertos"

    async def listar_recursos(self, dataset: str) -> list[dict[str, Any]]:
        """Recursos (arquivos) de um dataset CKAN."""
        chave = f"package_show:{dataset}"
        if (cache := self.ler_cache(chave)) is not None:
            return cache

        dados = await self.obter_json(
            f"{BASE_CKAN}/package_show",
            descricao=f"dataset {dataset}",
            params={"id": dataset},
        )
        recursos = (dados.get("result") or {}).get("resources", [])
        self.gravar_cache(chave, recursos)
        return recursos

    async def baixar_espelhos(self, dataset: str, arquivo: str) -> list[dict[str, Any]]:
        """
        Baixa um dump mensal de espelhos.

        Os arquivos são imutáveis, então o cache não expira.
        """
        chave = f"espelhos:{dataset}:{arquivo}"
        if (cache := self.ler_cache(chave)) is not None:
            return cache

        recursos = await self.listar_recursos(dataset)
        alvo = next(
            (r for r in recursos if r.get("format") == "JSON" and arquivo in (r.get("name") or "")),
            None,
        )
        if alvo is None:
            self.exigir_resultados([], fonte=self.nome, consulta=f"{dataset}/{arquivo}")

        dados = await self.obter_json(alvo["url"], descricao=f"{dataset}/{arquivo}")
        espelhos = dados if isinstance(dados, list) else []
        self.gravar_cache(chave, espelhos)
        return espelhos

    async def _arquivo_mais_recente(self, dataset: str) -> str:
        recursos = await self.listar_recursos(dataset)
        jsons = sorted(
            (r for r in recursos if r.get("format") == "JSON"),
            key=lambda r: r.get("name") or "",
            reverse=True,
        )
        self.exigir_resultados(jsons, fonte=self.nome, consulta=dataset)
        return jsons[0]["name"]

    async def buscar_acordaos(
        self,
        termos: str,
        *,
        orgao: str | Sequence[str] | None = None,
        arquivo: str | None = None,
        limite: int = 5,
        discipline: str | None = None,
    ) -> list[EvidenceItem]:
        """
        Busca acórdãos por termos, dentro do dump mensal de cada órgão.

        A filtragem é local porque a fonte publica arquivos, não um índice.
        Sem `orgao`, o(s) órgão(s) vêm da disciplina
        (`orgaos_stj_para_disciplina`); com mais de um, os resultados são
        reunidos e ordenados pela pontuação.

        Raises:
            SourceEmptyError: nenhum acórdão casou com os termos, ou todos os
                que casaram eram de outra matéria.
            SourceUnavailableError: a fonte não pôde ser consultada.
        """
        if orgao is None:
            orgaos = orgaos_stj_para_disciplina(discipline)
        elif isinstance(orgao, str):
            orgaos = (orgao,)
        else:
            orgaos = tuple(orgao)

        datasets = []
        for nome in orgaos:
            dataset = DATASETS_ESPELHOS.get(nome.upper())
            if dataset is None:
                raise ValueError(
                    f"órgão julgador desconhecido: {nome!r}. "
                    f"Disponíveis: {', '.join(sorted(DATASETS_ESPELHOS))}"
                )
            datasets.append(dataset)

        palavras = [t for t in re.split(r"\W+", _sem_acento(termos)) if len(t) > 3]
        if not palavras:
            raise ValueError(f"consulta sem termos aproveitáveis: {termos!r}")

        # Exigir cobertura, não uma palavra solta. Um único termo comum
        # ('termo', 'processo') aparece em quase todo acórdão e produziria
        # correspondência para qualquer consulta — inclusive uma sem relação
        # nenhuma com o acervo.
        minimo = 1 if len(palavras) == 1 else max(2, (len(palavras) + 1) // 2)

        pontuados: list[tuple[int, dict]] = []
        for dataset in datasets:
            nome_arquivo = arquivo or await self._arquivo_mais_recente(dataset)
            for espelho in await self.baixar_espelhos(dataset, nome_arquivo):
                corpo = _sem_acento(_texto_do_acordao(espelho))
                pontos = sum(1 for p in palavras if _contem_palavra(corpo, p))
                if pontos >= minimo:
                    pontuados.append((pontos, espelho))

        self.exigir_resultados(pontuados, fonte=self.nome, consulta=termos)

        coerentes = [(p, e) for p, e in pontuados if not _incoerente_com_disciplina(e, discipline)]
        if not coerentes:
            raise SourceEmptyError(
                self.nome,
                termos,
                f"{len(pontuados)} acórdão(s) de classe penal descartado(s) "
                f"por incoerência com {discipline}",
            )

        coerentes.sort(key=lambda x: -x[0])
        return [espelho_para_evidencia(e, discipline) for _p, e in coerentes[:limite]]
