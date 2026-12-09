"""
Cliente da API REST v2 da Exordial Jurisprudência.

Fonte de jurisprudência para fundamentar a peça modelo e a explicação teórica
das questões do tipo `peca`. Entra ao lado das fontes já integradas
(jurisprudencias.ai, STJ Dados Abertos, DataJud), sem substituí-las.

Contrato (https://jurisprudencia.exordial.ai/documentacao-api):

    GET /tribunals                                       tribunais habilitados
    GET /tribunals/{code}/jurisprudencias?q=             busca na ementa (até 20)
    GET /tribunals/{code}/jurisprudencias/{id}           detalhe do registro

Autenticação `Authorization: Bearer <EXORDIAL_API_KEY>`.

**Custo.** Cada busca bem-sucedida e cada detalhe custam R$ 0,15. Por isso o
cliente conta as chamadas faturáveis e recusa passar do teto configurado
(`EXORDIAL_MAX_CHAMADAS`, padrão 3 por instância — uma instância por geração).
Cache em disco com TTL evita pagar duas vezes pela mesma consulta, e não há
retry automático: cada tentativa que chega à API pode ser cobrada.

**Origem.** Os itens nascem `secondary` + `retrieved`: há texto (a ementa), mas
ele vem de um agregador e não do portal do tribunal. É etiqueta descritiva: no
material, todas as fontes têm o mesmo peso.

**Flag.** `EXORDIAL_HABILITADA` (padrão `false`). Desligada, `configurado` é
falso e nenhuma requisição sai — a fonte é pulada como o DataJud sem token.
"""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from ...models.evidence import EvidenceItem
from ...tools.exceptions import SourceEmptyError, SourceUnavailableError
from .base import FonteOficial

BASE = "https://jurisprudencia.exordial.ai/api/v2/public"

ENV_CHAVE = "EXORDIAL_API_KEY"
ENV_HABILITADA = "EXORDIAL_HABILITADA"
ENV_MAX_CHAMADAS = "EXORDIAL_MAX_CHAMADAS"
ENV_TRIBUNAIS = "EXORDIAL_TRIBUNAIS"

# Teto inicial do plano: 3 chamadas faturáveis por geração (R$ 0,45 à tarifa
# pública), contando busca e detalhe.
MAX_CHAMADAS_PADRAO = 3

# Ordem de varredura. Peça processual depende mais da jurisprudência do STJ
# (processo civil infraconstitucional) do que do STF.
TRIBUNAIS_PADRAO = ("stj", "stf")

# Consulta igual no mesmo dia não justifica nova cobrança.
TTL_CACHE_SEGUNDOS = 24 * 3600

# Status documentados pela API, traduzidos em motivo acionável.
MOTIVOS_HTTP = {
    401: "chave ausente, inválida ou revogada",
    402: "saldo insuficiente",
    429: "limite de requisições excedido",
    503: "proteção temporariamente indisponível",
}

_RE_STATUS = re.compile(r"HTTP (\d{3})")


def _verdadeiro(valor: str | None) -> bool:
    return (valor or "").strip().lower() in {"1", "true", "sim", "yes", "on"}


def _inteiro(valor: Any) -> int | None:
    texto = str(valor or "").strip()
    return int(texto) if texto.lstrip("-").isdigit() else None


def _para_data(valor: Any) -> date | None:
    texto = str(valor or "").strip()[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", texto):
        return None
    try:
        return datetime.strptime(texto, "%Y-%m-%d").date()
    except ValueError:
        return None


def tribunais_configurados() -> tuple[str, ...]:
    """Tribunais a varrer, de `EXORDIAL_TRIBUNAIS` ('stj,stf')."""
    bruto = (os.getenv(ENV_TRIBUNAIS) or "").strip()
    escolhidos = tuple(t.strip().lower() for t in bruto.split(",") if t.strip())
    return escolhidos or TRIBUNAIS_PADRAO


@dataclass
class ConsumoExordial:
    """Cota e custo lidos dos cabeçalhos, mais o que esta instância cobrou."""

    chamadas_faturaveis: int = 0
    creditos_cobrados: float = 0.0
    limite: int | None = None
    restante: int | None = None
    reinicia_em: int | None = None

    def resumo(self) -> str:
        partes = [f"{self.chamadas_faturaveis} chamada(s) faturável(is)"]
        if self.creditos_cobrados:
            partes.append(f"{self.creditos_cobrados:g} crédito(s)")
        if self.restante is not None:
            partes.append(f"cota {self.restante}/{self.limite or '?'}")
        return " · ".join(partes)


def jurisprudencia_para_evidencia(
    registro: dict[str, Any],
    *,
    tribunal: str,
    discipline: str | None = None,
) -> EvidenceItem:
    """Converte um registro da Exordial (busca ou detalhe) em `EvidenceItem`."""
    sigla = str(registro.get("tribunal_code") or tribunal).upper()
    numero = str(registro.get("numero_numero") or "").strip()
    # A busca pode marcar o termo encontrado; a marcação não é do julgado.
    ementa = re.sub(r"</?(em|mark|b|strong)>", "", str(registro.get("ementa") or "")).strip()
    identificador = str(registro.get("id") or "").strip()
    orgao = str(registro.get("departamento_do_tribunal") or "").strip()
    relator = str(registro.get("nome_do_julgador") or "").strip()
    url = str(registro.get("url") or registro.get("link") or "").strip()

    titulo = f"{sigla} {numero or identificador}".strip()
    return EvidenceItem(
        evidence_id=f"EXORDIAL:{sigla}:{identificador or numero or titulo}",
        source_type="judgment",
        authority_level="secondary",
        verification_status="retrieved" if ementa else "discovered",
        title=titulo,
        full_text=ementa,
        official_url=url or None,
        tribunal=sigla,
        process_number=numero or None,
        publication_date=_para_data(registro.get("data_publicacao")),
        judging_body=orgao or None,
        rapporteur=relator or None,
        discipline=discipline,
        metadata={
            "fonte": "exordial",
            "exordial_id": identificador or None,
            "instancia": registro.get("instancia"),
            # Ementa recortada pelo agregador: não descrever como inteiro teor.
            "content_scope": "summary",
        },
    )


def _registros(dados: Any) -> list[dict[str, Any]]:
    """Aceita lista pura ou envelope `{"data": [...]}`/`{"items": [...]}`."""
    if isinstance(dados, dict):
        dados = dados.get("data", dados.get("items", dados.get("results", [])))
    return [r for r in dados if isinstance(r, dict)] if isinstance(dados, list) else []


class ExordialClient(FonteOficial):
    """Busca e detalhe de jurisprudência na API v2 da Exordial."""

    nome = "exordial"
    timeout = 30.0
    # Sem retry: com teto de 3 chamadas, repetir uma busca instável esgotaria
    # o orçamento da geração inteira.
    tentativas = 1

    def __init__(
        self,
        *args: Any,
        chave: str | None = None,
        habilitada: bool | None = None,
        max_chamadas: int | None = None,
        tribunais: tuple[str, ...] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        self.chave = chave if chave is not None else (os.getenv(ENV_CHAVE) or "").strip()
        self.habilitada = (
            habilitada if habilitada is not None else _verdadeiro(os.getenv(ENV_HABILITADA))
        )
        if max_chamadas is None:
            max_chamadas = _inteiro(os.getenv(ENV_MAX_CHAMADAS)) or MAX_CHAMADAS_PADRAO
        self.max_chamadas = max_chamadas
        self.tribunais = tribunais or tribunais_configurados()
        self.consumo = ConsumoExordial()

    @property
    def configurado(self) -> bool:
        """Desligada pela flag ou sem chave: a fonte é pulada sem ruído."""
        return self.habilitada and bool(self.chave)

    @property
    def orcamento_restante(self) -> int:
        return max(self.max_chamadas - self.consumo.chamadas_faturaveis, 0)

    # ------------------------------------------------------------------ cache

    def _ler_cache_valido(self, chave: str) -> Any | None:
        registro = self.ler_cache(chave)
        if not isinstance(registro, dict) or "em" not in registro:
            return None
        if time.time() - float(registro["em"]) > TTL_CACHE_SEGUNDOS:
            return None
        return registro.get("dados")

    def _gravar_cache_com_ttl(self, chave: str, dados: Any) -> None:
        self.gravar_cache(chave, {"em": time.time(), "dados": dados})

    # ------------------------------------------------------------------- http

    def _cabecalhos(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.chave}", "Accept": "application/json"}

    def _registrar_consumo(self, resposta: Any, *, faturavel: bool) -> None:
        cab = resposta.headers
        if faturavel:
            # Sem o cabeçalho, conta a chamada: a tarifa é por consulta.
            unidades = _inteiro(cab.get("X-Billable-Units"))
            self.consumo.chamadas_faturaveis += unidades if unidades is not None else 1
        try:
            self.consumo.creditos_cobrados += float(cab.get("X-Credits-Charged") or 0)
        except ValueError:
            pass
        for campo, nome in (
            ("limite", "X-RateLimit-Limit"),
            ("restante", "X-RateLimit-Remaining"),
            ("reinicia_em", "X-RateLimit-Reset"),
        ):
            valor = _inteiro(cab.get(nome))
            if valor is not None:
                setattr(self.consumo, campo, valor)

    def _verificar_permissao(self, descricao: str, *, faturavel: bool) -> None:
        if not self.habilitada:
            raise SourceUnavailableError(self.nome, descricao, f"{ENV_HABILITADA} desligada")
        if not self.chave:
            raise SourceUnavailableError(
                self.nome, descricao, f"chave ausente — defina {ENV_CHAVE} no .env"
            )
        if faturavel and self.orcamento_restante <= 0:
            raise SourceUnavailableError(
                self.nome,
                descricao,
                f"teto de {self.max_chamadas} chamada(s) faturável(is) atingido nesta geração",
            )

    async def _obter(
        self,
        url: str,
        *,
        descricao: str,
        params: dict[str, Any] | None = None,
        faturavel: bool,
    ) -> Any:
        """GET autenticado, com flag, teto de custo e motivo para cada status."""
        self._verificar_permissao(descricao, faturavel=faturavel)
        try:
            resposta = await self.requisitar(
                "GET", url, descricao=descricao, params=params or {}, headers=self._cabecalhos()
            )
        except SourceUnavailableError as erro:
            achado = _RE_STATUS.search(erro.detail or "")
            status = int(achado.group(1)) if achado else None
            if status in MOTIVOS_HTTP:
                raise SourceUnavailableError(
                    self.nome, descricao, f"HTTP {status}: {MOTIVOS_HTTP[status]}"
                ) from erro
            raise

        self._registrar_consumo(resposta, faturavel=faturavel)
        try:
            return resposta.json()
        except ValueError as e:
            raise SourceUnavailableError(self.nome, descricao, f"resposta não é JSON: {e}") from e

    # -------------------------------------------------------------- endpoints

    async def listar_tribunais(self) -> list[dict[str, Any]]:
        """Catálogo de tribunais habilitados (não faturável)."""
        chave = "tribunals"
        if (cache := self._ler_cache_valido(chave)) is not None:
            return cache
        dados = await self._obter(f"{BASE}/tribunals", descricao="tribunais", faturavel=False)
        tribunais = _registros(dados)
        self._gravar_cache_com_ttl(chave, tribunais)
        return tribunais

    async def buscar(
        self,
        consulta: str,
        *,
        tribunal: str | None = None,
        limite: int = 5,
        discipline: str | None = None,
    ) -> list[EvidenceItem]:
        """
        Busca jurisprudência por texto livre na ementa.

        Raises:
            SourceUnavailableError: flag desligada, sem chave, teto atingido ou API fora.
            SourceEmptyError: a busca respondeu sem resultados.
        """
        consulta = (consulta or "").strip()
        if not consulta:
            raise ValueError("consulta vazia para a Exordial")
        tribunal = (tribunal or self.tribunais[0]).lower()

        chave = f"busca:{tribunal}:{consulta}"
        if (cache := self._ler_cache_valido(chave)) is not None:
            registros = cache
        else:
            dados = await self._obter(
                f"{BASE}/tribunals/{tribunal}/jurisprudencias",
                descricao=consulta,
                params={"q": consulta},
                faturavel=True,
            )
            registros = _registros(dados)
            self._gravar_cache_com_ttl(chave, registros)

        if not registros:
            raise SourceEmptyError(self.nome, consulta)
        return [
            jurisprudencia_para_evidencia(r, tribunal=tribunal, discipline=discipline)
            for r in registros[:limite]
        ]

    async def detalhar(
        self,
        jurisprudencia_id: str,
        *,
        tribunal: str,
        discipline: str | None = None,
    ) -> EvidenceItem:
        """
        Registro completo de uma jurisprudência (faturável).

        Normalmente desnecessário: a listagem já traz a ementa completa, e cada
        detalhe custa como uma busca.
        """
        tribunal = tribunal.lower()
        chave = f"detalhe:{tribunal}:{jurisprudencia_id}"
        if (cache := self._ler_cache_valido(chave)) is not None:
            registro = cache
        else:
            dados = await self._obter(
                f"{BASE}/tribunals/{tribunal}/jurisprudencias/{jurisprudencia_id}",
                descricao=jurisprudencia_id,
                faturavel=True,
            )
            registro = dados.get("data", dados) if isinstance(dados, dict) else None
            if not isinstance(registro, dict) or not registro:
                raise SourceEmptyError(self.nome, jurisprudencia_id)
            self._gravar_cache_com_ttl(chave, registro)
        return jurisprudencia_para_evidencia(registro, tribunal=tribunal, discipline=discipline)
