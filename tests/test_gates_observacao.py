"""
Gates de qualidade em modo observação (F8).

Duas coisas são testadas aqui, e a segunda é a que importa mais:

1. cada gate devolve o veredicto certo nos três estados — apurou e passou,
   apurou e reprovou, **não havia o que apurar**;
2. o resultado chega de fato à saída, nas chaves que o harness lê.

A segunda existe porque o defeito que esta fase corrige não foi um validador
errado: foi um validador correto, testado e **nunca chamado**. Um teste que só
exercita a função pura aprovaria exatamente esse estado.
"""

from __future__ import annotations

import importlib
import json

import pytest

from subjective_question_generation.models.evidence import EvidenceItem
from subjective_question_generation.models.schemas import FlowState, TipoQuestao
from subjective_question_generation.utils.citation_validator import (
    CitacaoEncontrada,
    ResultadoVerificacao,
)
from subjective_question_generation.utils.document_scope_validator import (
    LABEL_LASTRO_AUSENTE,
    DocumentScopeValidationResult,
    ScopeIssue,
)
from subjective_question_generation.validation.gates import (
    MODO_OBSERVACAO,
    gate_citacao_sem_lastro,
    gate_escopo_documental,
    gate_lastro_do_bundle,
    gate_norma_revogada,
)

pytestmark = pytest.mark.unit


# --------------------------------------------------------------------------
# Gate de norma revogada — doc 04 §2
# --------------------------------------------------------------------------
class TestGateNormaRevogada:
    def test_sem_consulta_registra_ausencia_de_dado(self):
        """
        Decisão 2: aprovação por ausência de dado é registrada como tal.

        Um gate que aprova em silêncio quando não sabe é indistinguível de um
        gate que funciona.
        """
        r = gate_norma_revogada([])

        assert r.aprovado
        assert not r.apurado
        assert "nenhuma consulta de vigência nesta geração" in r.motivo

    def test_norma_citada_sem_vigencia_apurada_nao_e_aprovacao_por_merito(self):
        """
        Fonte fora do ar não pode virar "nenhum dispositivo revogado".

        É a diferença que o painel já registra entre 1,4 normas citadas e 1,2
        com vigência apurada.
        """
        r = gate_norma_revogada([{"norma": "Lei 8.112/1990", "artigo": None, "situacao": None}])

        assert r.aprovado
        assert not r.apurado
        assert r.detalhes["citadas"] == 1
        assert r.detalhes["apuradas"] == 0

    def test_dispositivo_vigente_e_aprovacao_por_merito(self):
        r = gate_norma_revogada(
            [{"norma": "Lei 8.112/1990", "artigo": "37", "situacao": "VIGENTE", "revogado": False}]
        )

        assert r.aprovado
        assert r.apurado
        assert r.detalhes["apuradas"] == 1

    def test_dispositivo_revogado_reprova(self):
        r = gate_norma_revogada(
            [{"norma": "Lei 1.234/1990", "artigo": "5", "situacao": "REVOGADO", "revogado": True}]
        )

        assert not r.aprovado
        assert r.apurado
        assert r.detalhes["revogados"] == ["Lei 1.234/1990 art. 5"]

    def test_revogacao_de_inciso_nao_reprova_o_caput(self):
        """
        Decisão 3, e o caso real do doc 01 §2.

        O art. 8º da Lei 8.112/1990 tem incisos revogados e caput em pleno
        vigor. A apuração o marca `revogado=False` com as partes revogadas
        anotadas na situação; tratar os dois como um só faria o gate reprovar
        toda questão que cite o artigo.
        """
        r = gate_norma_revogada(
            [
                {
                    "norma": "Lei 8.112/1990",
                    "artigo": "8",
                    "situacao": "VIGENTE (partes revogadas: caput, Inciso 3)",
                    "revogado": False,
                }
            ]
        )

        assert r.aprovado
        assert r.apurado

    def test_concorda_com_a_propriedade_do_flowstate(self):
        """
        A lista de revogados existe em dois lugares: aqui e em
        `FlowState.dispositivos_revogados`, que alimenta o bloco de auditoria.
        Se divergirem, o relatório e o gate contam histórias diferentes.
        """
        legislacao = [
            {"norma": "Lei A", "artigo": "1", "situacao": "VIGENTE", "revogado": False},
            {"norma": "Lei B", "artigo": "2", "situacao": "REVOGADO", "revogado": True},
        ]
        state = FlowState(
            disciplina="Direito Civil",
            tipo_questao=TipoQuestao.PADRAO,
            legislacao_consultada=legislacao,
        )

        assert gate_norma_revogada(legislacao).detalhes["revogados"] == (
            state.dispositivos_revogados
        )


# --------------------------------------------------------------------------
# Gate de lastro
# --------------------------------------------------------------------------
class TestGateLastro:
    def test_sem_bundle_registra_ausencia_de_dado(self):
        r = gate_lastro_do_bundle(None)

        assert r.aprovado
        assert not r.apurado

    def test_lastro_insuficiente_reprova(self):
        r = gate_lastro_do_bundle(
            {
                "lastro_suficiente": False,
                "lastro_motivo": "apenas 114 palavras de lastro no bundle (mínimo 400)",
                "palavras_totais": 114,
                "lastro_minimo_da_modalidade": 400,
            }
        )

        assert not r.aprovado
        assert r.apurado
        assert r.detalhes["minimo_da_modalidade"] == 400

    def test_lastro_suficiente_aprova(self):
        r = gate_lastro_do_bundle(
            {
                "lastro_suficiente": True,
                "lastro_motivo": "2.584 palavras de lastro em 3 item(ns)",
                "palavras_totais": 2584,
                "lastro_minimo_da_modalidade": 800,
            }
        )

        assert r.aprovado
        assert r.apurado


# --------------------------------------------------------------------------
# Gate de citação sem lastro
# --------------------------------------------------------------------------
def _resultado_citacoes(verificadas: int, nao_verificadas: int) -> ResultadoVerificacao:
    r = ResultadoVerificacao()
    for i in range(verificadas):
        r.citacoes.append(CitacaoEncontrada("artigo", f"art. {i}", f"art {i}", verificada=True))
    for i in range(nao_verificadas):
        r.citacoes.append(CitacaoEncontrada("lei", f"Lei {i}/2022", f"lei {i} 2022"))
    r.total_citacoes = verificadas + nao_verificadas
    r.verificadas = verificadas
    r.nao_verificadas = nao_verificadas
    return r


class TestGateCitacaoSemLastro:
    def test_sem_citacao_alguma_registra_ausencia_de_dado(self):
        r = gate_citacao_sem_lastro(_resultado_citacoes(0, 0))

        assert r.aprovado
        assert not r.apurado

    def test_citacao_sem_lastro_reprova_e_conta(self):
        r = gate_citacao_sem_lastro(_resultado_citacoes(3, 2))

        assert not r.aprovado
        assert r.detalhes["sem_lastro"] == 2
        assert r.detalhes["total_citacoes"] == 5

    def test_todas_lastreadas_aprova(self):
        r = gate_citacao_sem_lastro(_resultado_citacoes(4, 0))

        assert r.aprovado
        assert r.apurado
        assert r.detalhes["sem_lastro"] == 0


# --------------------------------------------------------------------------
# Gate de escopo documental — a amarração com a F8.3
# --------------------------------------------------------------------------
class TestGateEscopoDocumental:
    def test_lastro_ausente_nao_vira_aprovacao_verde(self):
        """
        O risco que a F8 existe para não repetir.

        Antes da F8.3 o validador devolvia `is_valid=True` com zero issues
        quando não havia material; um gate construído em cima reportaria verde
        sem ter medido nada. Agora a issue existe, e o gate a traduz como
        **não apurado**.
        """
        resultado = DocumentScopeValidationResult()
        resultado.add_issue(
            ScopeIssue("lastro", LABEL_LASTRO_AUSENTE, "", "warning", "sem material")
        )

        r = gate_escopo_documental(resultado)

        assert r.aprovado
        assert not r.apurado

    def test_extrapolacao_bloqueante_reprova(self):
        resultado = DocumentScopeValidationResult()
        resultado.add_issue(
            ScopeIssue("pergunta_1", "emenda constitucional/ADCT", "EC 99", "bloqueante", "x")
        )

        r = gate_escopo_documental(resultado)

        assert not r.aprovado
        assert r.detalhes["bloqueantes"] == 1

    def test_apenas_avisos_aprova_mas_conta(self):
        resultado = DocumentScopeValidationResult()
        resultado.add_issue(
            ScopeIssue("padrao_resposta", "precedente ou tribunal específico", "STF", "warning", "x")
        )

        r = gate_escopo_documental(resultado)

        assert r.aprovado
        assert r.apurado
        assert r.detalhes["avisos"] == 1

    def test_sem_issue_alguma_e_aprovacao_por_merito(self):
        r = gate_escopo_documental(DocumentScopeValidationResult())

        assert r.aprovado
        assert r.apurado
        assert r.detalhes["issues"] == 0


# --------------------------------------------------------------------------
# A invariante da fase
# --------------------------------------------------------------------------
def test_nenhum_gate_bloqueia_em_modo_observacao():
    """
    Decisão 1: os gates nascem e permanecem em observação.

    Zero dispositivos revogados em três lotes de dez — não há sinal que
    justifique bloquear. Se algum dia `MODO_OBSERVACAO` virar `False`, este
    teste falha e obriga a decisão a ser explícita.
    """
    assert MODO_OBSERVACAO is True

    vereditos = [
        gate_norma_revogada(
            [{"norma": "L", "artigo": "1", "situacao": "REVOGADO", "revogado": True}]
        ),
        gate_lastro_do_bundle({"lastro_suficiente": False, "lastro_motivo": "fino"}),
        gate_citacao_sem_lastro(_resultado_citacoes(0, 3)),
        gate_escopo_documental(_escopo_com_bloqueante()),
    ]

    assert all(not v.aprovado for v in vereditos), "o cenário precisa ser de reprovação"
    assert not any(v.bloqueante for v in vereditos)


def _escopo_com_bloqueante() -> DocumentScopeValidationResult:
    resultado = DocumentScopeValidationResult()
    resultado.add_issue(ScopeIssue("pergunta_1", "rótulo", "ev", "bloqueante", "x"))
    return resultado


# --------------------------------------------------------------------------
# O nó do grafo
# --------------------------------------------------------------------------
def _estado(**over) -> FlowState:
    dados = {
        "disciplina": "Direito Administrativo",
        "tipo_questao": TipoQuestao.PADRAO,
        "texto_apoio": "O município contratou empresa terceirizada para a obra.",
        "perguntas": ["Analise a responsabilidade civil do Estado."],
        "padrao_resposta": (
            "Aplica-se o art. 37, §6º, da Constituição Federal, conforme a "
            "Súmula 473 e o entendimento do STF."
        ),
        "quesitos_variaveis": [],
        "referencias_rag": [],
    }
    dados.update(over)
    return FlowState(**dados)


def _no():
    """
    `etapas/__init__.py` reexporta os nomes e SOMBREIA os submódulos — para
    alcançar o módulo é preciso importá-lo pelo caminho completo.
    """
    return importlib.import_module(
        "subjective_question_generation.flow.etapas.avaliar_gates"
    )


class TestNoAvaliarGates:
    def test_produz_os_quatro_gates(self):
        state = _estado()
        _no().avaliar_gates(state, log_results=False)

        gates = {g["gate"] for g in state.auditoria_validacao["gates"]}
        assert gates == {
            "revoked_law_use",
            "insufficient_evidence",
            "unsupported_legal_citation",
            "document_scope_extrapolation",
        }

    def test_nenhum_gate_bloqueia_a_geracao(self):
        state = _estado()
        _no().avaliar_gates(state, log_results=False)

        assert all(not g["bloqueante"] for g in state.auditoria_validacao["gates"])

    def test_nao_levanta_com_estado_degenerado(self):
        """
        Observação que derruba geração paga não é observação.

        Estado sem resposta, sem perguntas e sem referências é o que sobra
        quando tudo a montante falhou — e é justamente aí que o nó não pode
        ser o que quebra.
        """
        state = _estado(padrao_resposta=None, perguntas=None, referencias_rag=None)
        _no().avaliar_gates(state, log_results=False)

        assert state.auditoria_validacao is not None

    def test_passthrough_com_pipeline_desligado(self, monkeypatch):
        monkeypatch.setenv("USE_EVIDENCE_PIPELINE", "false")
        state = _estado()
        _no().avaliar_gates(state, log_results=False)

        assert state.auditoria_validacao is None

    def test_recarrega_os_julgados_do_bundle_persistido(self, tmp_path):
        """
        O bundle NÃO viaja no estado (desvio 2 do PROGRESSO).

        Esta é a única etapa que precisa do inteiro teor, e ela o relê do
        arquivo persistido no congelamento. Sem os julgados, a citação do
        próprio acórdão que ancorou a questão apareceria como invenção.
        """
        acordao = EvidenceItem(
            evidence_id="STJ:REsp 1.234.567",
            source_type="judgment",
            authority_level="official_primary",
            verification_status="content_verified",
            title="RECURSO ESPECIAL Nº 1.234.567/SP",
            full_text=(
                "A responsabilidade civil do Estado por ato de empresa terceirizada "
                "depende de comprovada falha na fiscalização contratual. " * 20
            ),
            tribunal="STJ",
            process_number="1234567",
            official_url="https://processo.stj.jus.br/1234567",
        )
        arquivo = tmp_path / "bundle.json"
        arquivo.write_text(
            json.dumps({"items": [acordao.model_dump(mode="json")]}, ensure_ascii=False),
            encoding="utf-8",
        )

        state = _estado(resumo_evidencia={"arquivo": str(arquivo)})
        itens, disponivel = _no()._itens_do_bundle(state)

        assert disponivel
        assert [i.evidence_id for i in itens] == ["STJ:REsp 1.234.567"]

    def test_bundle_ilegivel_e_registrado_como_indisponivel(self, tmp_path):
        """
        Sem os julgados, uma via de lastro está fora do ar e a contagem de
        citações sem lastro superestima a invenção. Isso precisa aparecer no
        relatório, senão vira defeito medido.
        """
        state = _estado(resumo_evidencia={"arquivo": str(tmp_path / "nao-existe.json")})
        _no().avaliar_gates(state, log_results=False)

        vias = state.auditoria_validacao["citacoes"]["vias_de_lastro"]
        assert vias["bundle_relido_do_disco"] is False


class TestMaterialComoLastro:
    """
    O material renderizado é a via de lastro que não depende do disco.

    Descoberta na primeira verificação real da F8: com `RESEARCH_CACHE_DIR`
    apontando para o caminho do container, o bundle não é gravado e o
    recarregamento devolve zero julgados. A citação tirada do próprio material
    passaria então a ser contada como invenção.
    """

    MATERIAL = (
        "JURISPRUDÊNCIA RECUPERADA — consulta: 'prazo em dobro fazenda pública'\n"
        "[1] AgInt no REsp 1.999.888/SP\n"
        "tribunal: STJ\n"
        "O art. 183 do CPC assegura prazo em dobro à Fazenda Pública para todas "
        "as suas manifestações processuais, contado da intimação pessoal."
    )

    def test_citacao_tirada_do_material_tem_lastro(self):
        state = _estado(
            padrao_resposta="Incide o art. 183 do CPC, com prazo em dobro.",
            material_pesquisado=self.MATERIAL,
        )
        _no().avaliar_gates(state, log_results=False)

        citacoes = state.auditoria_validacao["citacoes"]
        assert citacoes["sem_lastro"] == 0
        assert citacoes["vias_de_lastro"]["material_renderizado"] is True

    def test_sem_o_material_a_mesma_citacao_apareceria_como_invencao(self):
        """A régua do teste anterior: sem a via, o número muda."""
        state = _estado(padrao_resposta="Incide o art. 183 do CPC, com prazo em dobro.")
        _no().avaliar_gates(state, log_results=False)

        citacoes = state.auditoria_validacao["citacoes"]
        assert "art. 183" in {c["texto"] for c in citacoes["nao_verificadas"]}
        assert citacoes["vias_de_lastro"]["material_renderizado"] is False

    def test_o_aviso_de_ausencia_de_material_nao_conta_como_lastro(self):
        """
        `SEM_MATERIAL` é a INSTRUÇÃO usada quando nada foi recuperado. Tratá-la
        como material lastrearia citações no próprio aviso de que não há lastro.
        """
        from subjective_question_generation.research.material import SEM_MATERIAL

        state = _estado(material_pesquisado=SEM_MATERIAL)
        _no().avaliar_gates(state, log_results=False)

        vias = state.auditoria_validacao["citacoes"]["vias_de_lastro"]
        assert vias["material_renderizado"] is False

    def test_o_material_tambem_lastreia_o_escopo_documental(self):
        """
        Mesma união de fontes para o outro validador (doc 04 §1, correção 3):
        o termo controlado que aparece no material não é extrapolação.
        """
        state = _estado(
            texto_apoio="A Fazenda Pública foi intimada pessoalmente.",
            perguntas=["Analise o prazo da Fazenda Pública para recorrer."],
            padrao_resposta="Prazo em dobro para a Fazenda Pública.",
            material_pesquisado=self.MATERIAL,
        )
        _no().avaliar_gates(state, log_results=False)

        rotulos = {
            i["rotulo"] for i in state.auditoria_validacao["escopo_documental"]["issues"]
        }
        assert "responsabilidade estatal" not in rotulos


# --------------------------------------------------------------------------
# Plumbing do LangGraph — os três pontos obrigatórios
# --------------------------------------------------------------------------
class TestPlumbingDoGrafo:
    def test_campo_esta_declarado_no_flowstate(self):
        """Chave não declarada é descartada em silêncio pelo LangGraph."""
        assert "auditoria_validacao" in FlowState.model_fields

    def test_no_esta_registrado_nos_requisitos(self):
        """Wrapper sem entrada em get_step_requirements levanta KeyError."""
        from subjective_question_generation.utils.state_helpers import get_step_requirements

        assert "avaliar_gates" in get_step_requirements()

    def test_campo_esta_no_updates_do_no(self):
        """
        O terceiro ponto. Faltando ele, o nó calcula tudo e o LangGraph
        descarta a escrita sem erro nenhum.
        """
        import inspect

        from subjective_question_generation.flow import questao_flow

        fonte = inspect.getsource(questao_flow.run_avaliar_gates)
        assert '"auditoria_validacao": state.auditoria_validacao' in fonte

    def test_no_esta_entre_quesitos_e_formatacao(self):
        from subjective_question_generation.flow.questao_flow import get_questao_graph

        arestas = {(e.source, e.target) for e in get_questao_graph().get_graph().edges}
        assert ("gerar_quesitos", "avaliar_gates") in arestas
        assert ("avaliar_gates", "formatar_questao") in arestas
        assert ("gerar_quesitos", "formatar_questao") not in arestas

    def test_sobrevive_ao_round_trip_do_estado(self):
        from subjective_question_generation.utils.state_helpers import create_state_update

        state = _estado()
        _no().avaliar_gates(state, log_results=False)
        antes = state.auditoria_validacao

        d = create_state_update(state, {"auditoria_validacao": antes}, "avaliar_gates")
        assert FlowState(**d).auditoria_validacao == antes


# --------------------------------------------------------------------------
# O contrato com o harness — a razão de a métrica existir
# --------------------------------------------------------------------------
def _harness():
    import importlib.util
    from pathlib import Path

    caminho = Path(__file__).resolve().parent.parent / "scripts" / "harness_baseline.py"
    spec = importlib.util.spec_from_file_location("harness_baseline", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


class TestContratoComOHarness:
    """
    As chaves são contrato, não detalhe de serialização.

    `_issues_bloqueantes_escopo` conta `i.get("severidade") == "bloqueante"`.
    `ScopeIssue.as_dict()` emite `severity`, em inglês. Projetar o dict cru na
    saída devolveria **zero** — "medido e deu zero" — para uma questão com
    issue bloqueante. Pior que não medir, e sem erro visível.
    """

    def _auditoria(self, state: FlowState) -> dict:
        from subjective_question_generation.flow.etapas.formatar_questao import (
            _montar_auditoria,
        )

        return _montar_auditoria(state)

    def test_o_harness_le_as_citacoes_sem_lastro(self):
        state = _estado()
        _no().avaliar_gates(state, log_results=False)
        questao = {"evidencias_auditoria": self._auditoria(state)}

        medido = _harness()._citacoes_sem_lastro(questao)

        assert isinstance(medido, int), "métrica voltou a 'não medido'"
        assert medido == state.auditoria_validacao["citacoes"]["sem_lastro"]

    def test_o_harness_conta_as_issues_bloqueantes_de_escopo(self):
        state = _estado()
        _no().avaliar_gates(state, log_results=False)
        state.auditoria_validacao["escopo_documental"]["issues"].append(
            {
                "secao": "pergunta_1",
                "rotulo": "emenda constitucional/ADCT",
                "evidencia": "EC 99",
                "severidade": "bloqueante",
                "motivo": "teste",
            }
        )
        questao = {"evidencias_auditoria": self._auditoria(state)}

        assert _harness()._issues_bloqueantes_escopo(questao) == 1

    def test_sem_o_no_as_duas_metricas_ficam_nao_medido(self):
        """
        O estado anterior à F8, travado como regressão.

        Se alguém desligar o nó do grafo, estas duas linhas do painel voltam a
        `None` — e é isso que o teste torna visível.
        """
        harness = _harness()
        questao = {"evidencias_auditoria": self._auditoria(_estado())}

        assert harness._citacoes_sem_lastro(questao) is None
        assert harness._issues_bloqueantes_escopo(questao) is None


class TestAderenciaDoMaterial:
    """
    A grandeza contínua por trás da linha que decide o projeto.

    O booleano de 33% foi mantido para preservar a comparabilidade das seis
    medições, mas ele descarta a informação de que se precisa para saber se o
    corte está no lugar: no lote de 20/08/2026 cinco dos sete valores caíram a
    menos de dez pontos da fronteira.
    """

    def _questao(self, material: str, apoio: str) -> dict:
        return {
            "evidencias_auditoria": {"material_pesquisado": material},
            "texto_apoio": apoio,
        }

    def test_sem_material_e_none_e_nao_zero(self):
        """
        `None` é "não houve material"; zero seria "houve e foi ignorado".
        Colapsar os dois é o defeito que esta métrica existe para não cometer.
        """
        harness = _harness()

        assert harness._aderencia_do_material({"evidencias_auditoria": {}}) is None
        assert harness._jurisprudencia_usada({"evidencias_auditoria": {}}) is None

    def test_devolve_a_fracao_e_nao_so_o_veredicto(self):
        harness = _harness()
        questao = self._questao(
            "prescricao quinquenal fazenda publica tributaria execucao",
            "A prescricao quinquenal contra a fazenda publica foi discutida.",
        )

        aderencia = harness._aderencia_do_material(questao)

        assert isinstance(aderencia, float)
        assert 0.0 <= aderencia <= 1.0

    def test_o_booleano_concorda_com_a_fracao_no_limiar(self):
        harness = _harness()
        questao = self._questao(
            "prescricao quinquenal fazenda publica tributaria execucao",
            "A prescricao quinquenal contra a fazenda publica foi discutida.",
        )

        esperado = harness._aderencia_do_material(questao) >= 0.33
        assert harness._jurisprudencia_usada(questao) is esperado

    def test_questao_antiga_com_ancora_renderizada_ainda_e_medida(self):
        harness = _harness()
        questao = {
            "evidencias_auditoria": {"ancora_renderizada": "prescricao quinquenal fazenda"},
            "texto_apoio": "A prescricao quinquenal da fazenda.",
        }
        assert isinstance(harness._aderencia_do_material(questao), float)

    def test_mediana_ignora_execucoes_sem_material(self):
        """Execução sem material não conta como adesão zero — ela não conta."""
        harness = _harness()

        assert harness._mediana([0.24, None, 0.40, None]) == 0.32
