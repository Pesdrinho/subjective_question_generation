"""
Orquestração da pesquisa jurídica.

Encadeia descoberta → recuperação → verificação → bundle. Todas as fontes
disponíveis são consultadas e tudo o que vier com texto entra no bundle com o
mesmo peso: não há ordem de autoridade nem item principal.

Degradação é explícita: quando uma fonte oficial falha, o fato é registrado em
`fontes_com_falha` e a pesquisa segue com as demais. O que **não** acontece é a
falha virar silêncio — se ao final não houver material utilizável, o
orquestrador levanta erro em vez de devolver um bundle vazio.

Fontes:

- **corpus vetorial** — já recuperado, não custa rede;
- **STJ Dados Abertos** — acórdãos do dump mensal, filtrados pela consulta
  formulada (sem o nome da disciplina, que casa com qualquer acórdão longo);
- **jurisprudencias.ai** — busca por texto livre em 16 tribunais. Consulta cada
  tribunal configurado; só para se a fonte falhar (cota estourada ou fora);
- **Exordial** — busca por texto livre na ementa, em cada tribunal de
  `EXORDIAL_TRIBUNAIS`. Atrás de `EXORDIAL_HABILITADA`; a listagem já traz a
  ementa completa, então não há chamada de detalhe;
- **Senado Legis** — identidade e vigência das normas citadas;
- **DataJud** — só identidade processual; pulado sem chave.

O LexML saiu: seu endpoint SRU responde com página anti-bot há meses, e manter
uma fonte que falha em 100% das execuções só polui o relatório. O papel dele
— legislação federal — passou ao Senado, que é público e não tem desafio.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..flow_logging.research_logger import BlocoPesquisa, ResearchLog
from ..models.evidence import EvidenceBundle, EvidenceItem
from ..tools.exceptions import SourceEmptyError, SourceError
from .evidence_builder import (
    EvidenceBuilderError,
    bundle_tem_lastro_suficiente,
    chunk_para_evidencia,
    construir_bundle,
)
from .sources.datajud import DataJudClient
from .sources.exordial import ExordialClient
from .sources.jurisprudencias_ai import JurisprudenciasAIClient
from .sources.planalto import PlanaltoClient
from .sources.senado_legis import SenadoLegisClient
from .sources.stj_open_data import STJOpenDataClient, orgaos_stj_para_disciplina


@dataclass
class RelatorioPesquisa:
    """O que cada fonte produziu — a trilha de auditoria da pesquisa."""

    consulta: str
    discipline: str
    itens: list[EvidenceItem] = field(default_factory=list)
    fontes_consultadas: list[str] = field(default_factory=list)
    fontes_com_falha: dict[str, str] = field(default_factory=dict)
    fontes_vazias: list[str] = field(default_factory=list)
    bloco: BlocoPesquisa | None = None

    @property
    def tem_material(self) -> bool:
        return bool(self.itens)

    @property
    def palavras(self) -> int:
        return sum(i.palavras for i in self.itens)

    @property
    def jurisprudencia(self) -> list[EvidenceItem]:
        """Só os julgados — o que a geração deve manter em contexto."""
        return [i for i in self.itens if i.source_type == "judgment"]

    def resumo(self) -> str:
        """A árvore do bloco quando há log; o resumo textual como reserva."""
        if self.bloco is not None:
            return self.bloco.render()
        linhas = [
            f"🔎 '{self.consulta}' | {self.discipline}",
            f"   {len(self.itens)} item(ns), {self.palavras} palavras",
            f"   consultadas: {', '.join(self.fontes_consultadas) or 'nenhuma'}",
        ]
        if self.fontes_vazias:
            linhas.append(f"   sem resultado: {', '.join(self.fontes_vazias)}")
        for fonte, motivo in self.fontes_com_falha.items():
            linhas.append(f"   falhou: {fonte} — {motivo}")
        return "\n".join(linhas)


class ResearchOrchestrator:
    """Coordena as fontes e entrega um `EvidenceBundle` congelado."""

    def __init__(
        self,
        stj: STJOpenDataClient | None = None,
        datajud: DataJudClient | None = None,
        senado: SenadoLegisClient | None = None,
        jurisprudencias: JurisprudenciasAIClient | None = None,
        planalto: PlanaltoClient | None = None,
        exordial: ExordialClient | None = None,
        log: ResearchLog | None = None,
    ) -> None:
        self.stj = stj or STJOpenDataClient()
        self.datajud = datajud or DataJudClient()
        self.senado = senado or SenadoLegisClient()
        self.jurisprudencias = jurisprudencias or JurisprudenciasAIClient()
        self.planalto = planalto or PlanaltoClient()
        self.exordial = exordial or ExordialClient()
        self.log = log or ResearchLog()

    async def fechar(self) -> None:
        for cliente in (
            self.stj,
            self.datajud,
            self.senado,
            self.jurisprudencias,
            self.planalto,
            self.exordial,
        ):
            await cliente.fechar()

    async def __aenter__(self) -> ResearchOrchestrator:
        return self

    async def __aexit__(self, *_exc) -> None:
        await self.fechar()

    async def pesquisar(
        self,
        consulta: str,
        *,
        discipline: str,
        chunks_corpus: list[dict[str, Any]] | None = None,
        consulta_jurisprudencia: str = "",
        orgao_stj: str | None = None,
        limite_por_fonte: int = 3,
    ) -> RelatorioPesquisa:
        """
        Consulta as fontes disponíveis e reúne o material.

        `consulta_jurisprudencia` é a query formulada pelo agente; sem ela, a
        busca de jurisprudência cai para `consulta`. A distinção existe porque
        o agente sabe o recorte temático pedido e produz query melhor que o
        nome cru da disciplina.

        Sem `orgao_stj`, o órgão do STJ sai da disciplina: Turmas de direito
        privado, penal ou público, e Corte Especial para o que não mapeia.
        """
        with self.log.bloco("PESQUISA", f"{discipline} · '{consulta[:48]}'") as bloco:
            return await self._pesquisar_no_bloco(
                bloco,
                consulta,
                discipline=discipline,
                chunks_corpus=chunks_corpus,
                consulta_jurisprudencia=consulta_jurisprudencia,
                orgao_stj=orgao_stj,
                limite_por_fonte=limite_por_fonte,
            )

    async def _pesquisar_no_bloco(
        self,
        bloco: BlocoPesquisa,
        consulta: str,
        *,
        discipline: str,
        chunks_corpus: list[dict[str, Any]] | None = None,
        consulta_jurisprudencia: str = "",
        orgao_stj: str | None = None,
        limite_por_fonte: int = 3,
    ) -> RelatorioPesquisa:
        """
        Consulta as fontes dentro de um bloco de log já aberto.

        Separado de `pesquisar` porque o bloco só é impresso ao fechar, e o
        rodapé precisa mencionar o bundle — que só existe depois. Quem chama
        `montar_bundle` mantém o bloco aberto até lá.
        """
        relatorio = RelatorioPesquisa(consulta=consulta, discipline=discipline, bloco=bloco)

        if chunks_corpus:
            with ResearchLog.fonte(bloco, "corpus vetorial", consulta) as registro:
                itens = [chunk_para_evidencia(c, discipline) for c in chunks_corpus]
                relatorio.itens.extend(itens)
                relatorio.fontes_consultadas.append("corpus vetorial")
                registro.concluir(len(itens), unidade="trechos", origem="cache")

        # A consulta material (sem disciplina nem vocabulário de peça) vai às
        # bases de jurisprudência. No filtro local do STJ, palavras genéricas
        # como "direito" e "processo" casam com qualquer acórdão longo.
        consulta_juris = consulta_jurisprudencia.strip() or consulta
        orgaos = (orgao_stj,) if orgao_stj else orgaos_stj_para_disciplina(discipline)
        await self._consultar(
            relatorio,
            bloco,
            "STJ Dados Abertos",
            consulta_juris,
            self.stj.buscar_acordaos(
                consulta_juris, orgao=orgaos, limite=limite_por_fonte, discipline=discipline
            ),
            cliente=self.stj,
            unidade="acórdãos",
        )

        if self.jurisprudencias.configurado:
            await self._consultar_jurisprudencias(
                relatorio, bloco, consulta_juris, discipline=discipline
            )
        else:
            self._pular(relatorio, bloco, "jurisprudencias.ai", "sem token, pulado")

        if self.exordial.configurado:
            await self._consultar_exordial(
                relatorio, bloco, consulta_juris, discipline=discipline, limite=limite_por_fonte
            )
        else:
            self._pular(relatorio, bloco, "Exordial", "desligada ou sem chave, pulada")

        await self._consultar(
            relatorio,
            bloco,
            "Senado Legis",
            consulta,
            self.senado.buscar_normas(consulta, limite=limite_por_fonte, discipline=discipline),
            cliente=self.senado,
            unidade="normas",
        )

        # DataJud só agrega identidade processual; sem chave, é pulado sem ruído.
        if self.datajud.configurado:
            await self._consultar(
                relatorio,
                bloco,
                "DataJud",
                consulta,
                self.datajud.buscar_processos(limite=limite_por_fonte),
                cliente=self.datajud,
                unidade="processos",
            )
        else:
            self._pular(relatorio, bloco, "DataJud", "sem chave, pulado")

        bloco.resumo = f"{len(relatorio.itens)} item(ns) · {relatorio.palavras} palavras"

        return relatorio

    async def _consultar_jurisprudencias(
        self,
        relatorio: RelatorioPesquisa,
        bloco: BlocoPesquisa,
        consulta: str,
        *,
        discipline: str,
    ) -> None:
        """
        Consulta cada tribunal configurado e soma o que vier.

        Não para no primeiro resultado: todas as fontes entram no material com
        o mesmo peso. Só interrompe quando a fonte falha (cota estourada ou
        fora) — insistir nos demais tribunais queimaria o que restou da cota.
        """
        for tribunal in self.jurisprudencias.tribunais:
            nome = f"jurisprudencias.ai[{tribunal}]"
            await self._consultar(
                relatorio,
                bloco,
                nome,
                consulta,
                self.jurisprudencias.buscar_decisoes(
                    consulta, tribunal=tribunal, limite=1, discipline=discipline
                ),
                cliente=self.jurisprudencias,
                unidade="acórdãos",
            )
            if nome in relatorio.fontes_com_falha:
                return

    async def _consultar_exordial(
        self,
        relatorio: RelatorioPesquisa,
        bloco: BlocoPesquisa,
        consulta: str,
        *,
        discipline: str,
        limite: int,
    ) -> None:
        """
        Uma busca por tribunal configurado; cada busca custa um crédito.

        A listagem já traz a ementa completa, então não há chamada de detalhe.
        O teto de chamadas por geração fica no próprio cliente: atingido, a
        busca levanta `SourceUnavailableError` e a varredura para.
        """
        for tribunal in self.exordial.tribunais:
            nome = f"Exordial[{tribunal}]"
            await self._consultar(
                relatorio,
                bloco,
                nome,
                consulta,
                self.exordial.buscar(
                    consulta, tribunal=tribunal, limite=limite, discipline=discipline
                ),
                cliente=self.exordial,
                unidade="ementas",
            )
            if nome in relatorio.fontes_com_falha:
                return

    @staticmethod
    def _pular(relatorio: RelatorioPesquisa, bloco: BlocoPesquisa, nome: str, motivo: str) -> None:
        """Registra uma fonte deliberadamente não consultada."""
        with ResearchLog.fonte(bloco, nome) as registro:
            registro.pular(motivo)

    @staticmethod
    async def _consultar(
        relatorio: RelatorioPesquisa,
        bloco: BlocoPesquisa,
        nome: str,
        consulta: str,
        coroutine,
        *,
        cliente: Any = None,
        unidade: str = "itens",
    ) -> None:
        """Executa uma fonte, registrando vazio e falha de formas distintas."""
        relatorio.fontes_consultadas.append(nome)
        antes = getattr(cliente, "chamadas_rede", 0)
        with ResearchLog.fonte(bloco, nome, consulta) as registro:
            try:
                itens = await coroutine
                relatorio.itens.extend(itens)
                depois = getattr(cliente, "chamadas_rede", 0)
                registro.concluir(
                    len(itens),
                    unidade=unidade,
                    origem="rede" if depois > antes else "cache",
                )
            except SourceEmptyError as e:
                relatorio.fontes_vazias.append(nome)
                registro.vazio(e.detail or "sem resultados")
            except SourceError as e:
                relatorio.fontes_com_falha[nome] = e.detail or str(e)
                registro.falhar(e.detail or str(e))
            except Exception as e:
                motivo = f"{type(e).__name__}: {e}"
                relatorio.fontes_com_falha[nome] = motivo
                registro.falhar(motivo)

    async def montar_bundle(
        self,
        consulta: str,
        *,
        discipline: str,
        chunks_corpus: list[dict[str, Any]] | None = None,
        consulta_jurisprudencia: str = "",
        orgao_stj: str | None = None,
        research_model: str = "",
    ) -> tuple[EvidenceBundle, RelatorioPesquisa]:
        """
        Pesquisa e monta o bundle congelado.

        Raises:
            EvidenceBuilderError: nenhuma fonte produziu material utilizável.
        """
        # O bloco engloba a montagem para que a árvore impressa já termine com
        # a linha do bundle — ler as fontes e o resultado em dois lugares
        # separados do log foi exatamente o que tornou a pesquisa invisível.
        with self.log.bloco("PESQUISA", f"{discipline} · '{consulta[:48]}'") as bloco:
            relatorio = await self._pesquisar_no_bloco(
                bloco,
                consulta,
                discipline=discipline,
                chunks_corpus=chunks_corpus,
                consulta_jurisprudencia=consulta_jurisprudencia,
                orgao_stj=orgao_stj,
            )

            if not relatorio.tem_material:
                detalhes = "; ".join(f"{k}: {v}" for k, v in relatorio.fontes_com_falha.items())
                bloco.resumo = "⛔ nenhuma evidência utilizável"
                raise EvidenceBuilderError(
                    f"nenhuma fonte produziu evidência para '{consulta}'. "
                    f"Vazias: {', '.join(relatorio.fontes_vazias) or 'nenhuma'}. "
                    f"Falhas: {detalhes or 'nenhuma'}"
                )

            bundle = construir_bundle(
                relatorio.itens,
                discipline=discipline,
                research_query=consulta,
                research_model=research_model,
            )

            suficiente, motivo = bundle_tem_lastro_suficiente(bundle)
            if not suficiente:
                # Não é erro: é um bundle magro, e quem consome precisa saber.
                relatorio.fontes_com_falha["lastro"] = motivo

            bloco.resumo = (
                f"bundle {bundle.bundle_id} · {len(bundle.items)} itens · "
                f"{bundle.palavras_totais} palavras · "
                f"{'lastro ok' if suficiente else '⚠️ lastro fino'}"
            )

        return bundle, relatorio
