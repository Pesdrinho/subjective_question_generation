"""
Rubrica da correção (`grading/rubrica.py`).

As questões vêm de `tests/fixtures/correcao/`: uma questão REAL do pipeline por
modalidade, copiada de `outputs/` (que não é versionado nem entra na imagem
Docker, onde a suíte também roda). Testar contra saída real é o que pega o
formato que a geração produz de fato — conceitos 2–4 vazios nos binários,
quesito específico sem descritor, `nao_aplica` nulo.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from subjective_question_generation.grading import rubrica as R
from subjective_question_generation.grading.models import OrigemQuesito
from subjective_question_generation.grading.rubrica import (
    PESO_PADRAO,
    carregar_pesos,
    montar_rubrica,
    normalizar_nome,
    peso_quesito,
)
from subjective_question_generation.models.schemas import (
    QuesitoPergunta,
    QuestaoJuridica,
    TipoPeca,
    TipoQuestao,
)
from subjective_question_generation.question_config.quesitos_loader import (
    extrair_quesitos_fixos_do_yaml,
)

pytestmark = pytest.mark.unit

FIXTURES = Path(__file__).parent / "fixtures" / "correcao"

# arquivo → (tipo_questao, tipo_peca, fixos no YAML)
MODALIDADES = {
    "questao_padrao.json": ("padrao", None, 2),
    "questao_parecer.json": ("parecer", None, 6),
    "questao_peca_peticao_inicial.json": ("peca", "peticao_inicial", 11),
    "questao_peca_contestacao.json": ("peca", "contestacao", 8),
    "questao_peca_apelacao.json": ("peca", "apelacao", 15),
    "questao_peca_agravo_instrumento.json": ("peca", "agravo_instrumento", 14),
    "questao_peca_recurso_especial.json": ("peca", "recurso_especial", 17),
    "questao_peca_recurso_extraordinario.json": ("peca", "recurso_extraordinario", 17),
}


def _carregar(arquivo: str) -> QuestaoJuridica:
    return QuestaoJuridica.model_validate(json.loads((FIXTURES / arquivo).read_text("utf-8")))


def _descritores_genericos() -> dict[str, str]:
    return {f"conceito_{i}": f"descritor {i}" for i in range(5)}


def _questao_sintetica(
    tipo: TipoQuestao,
    peca: TipoPeca | None = None,
    especificos: list[QuesitoPergunta] | None = None,
    fixos: list[QuesitoPergunta] | None = None,
) -> QuestaoJuridica:
    """Questão mínima com os fixos reais do YAML da modalidade."""
    return QuestaoJuridica(
        id_questao="questao_sintetica",
        disciplina="Direito Administrativo",
        tipo_questao=tipo,
        tipo_peca=peca,
        texto_apoio="caso",
        tipo_texto_apoio="caso",
        perguntas=["pergunta"],
        padrao_resposta="espelho",
        topicos_avaliacao=[],
        quesitos_fixos=fixos if fixos is not None else extrair_quesitos_fixos_do_yaml(tipo, peca),
        quesitos_especificos=especificos
        if especificos is not None
        else [QuesitoPergunta(nome="Tese Central", **_descritores_genericos())],
        tempo_geracao_segundos=0.0,
        timestamp_criacao=0,
    )


# --------------------------------------------------------------------------- #
#                         Questões reais, uma por modalidade                   #
# --------------------------------------------------------------------------- #


class TestRubricaQuestoesReais:
    @pytest.mark.parametrize("arquivo", list(MODALIDADES))
    def test_fixture_e_da_modalidade_declarada(self, arquivo):
        tipo, peca, fixos_yaml = MODALIDADES[arquivo]
        q = _carregar(arquivo)
        assert (q.tipo_questao, q.tipo_peca) == (tipo, peca)
        assert len(q.quesitos_fixos) == fixos_yaml

    @pytest.mark.parametrize("arquivo", list(MODALIDADES))
    def test_ids_estaveis_fixos_antes_dos_especificos(self, arquivo):
        q = _carregar(arquivo)
        rubrica = montar_rubrica(q)

        esperado = [f"F{i:02d}" for i in range(1, len(q.quesitos_fixos) + 1)] + [
            f"E{i:02d}" for i in range(1, len(q.quesitos_especificos) + 1)
        ]
        assert [r.id for r in rubrica] == esperado
        assert [r.nome for r in rubrica] == [
            x.nome for x in q.quesitos_fixos + q.quesitos_especificos
        ]
        assert all(r.origem == OrigemQuesito.FIXO for r in rubrica if r.id.startswith("F"))
        assert all(r.origem == OrigemQuesito.ESPECIFICO for r in rubrica if r.id.startswith("E"))

    @pytest.mark.parametrize("arquivo", list(MODALIDADES))
    def test_montar_duas_vezes_da_o_mesmo_resultado(self, arquivo):
        q = _carregar(arquivo)
        assert montar_rubrica(q) == montar_rubrica(q)

    @pytest.mark.parametrize("arquivo", list(MODALIDADES))
    def test_especificos_sao_0_a_4(self, arquivo):
        for r in montar_rubrica(_carregar(arquivo)):
            if r.origem == OrigemQuesito.ESPECIFICO:
                assert r.conceito_maximo == 4
                assert sorted(r.descritores) == [0, 1, 2, 3, 4]
                assert not r.binario

    @pytest.mark.parametrize(
        "arquivo", [a for a, (tipo, _, _) in MODALIDADES.items() if tipo != "padrao"]
    )
    def test_fixos_de_parecer_e_peca_sao_binarios(self, arquivo):
        fixos = [r for r in montar_rubrica(_carregar(arquivo)) if r.origem == OrigemQuesito.FIXO]
        assert fixos
        for r in fixos:
            assert r.binario, r.nome
            # Os conceitos 2–4 chegam como "" na questão: não podem virar descritor.
            assert sorted(r.descritores) == [0, 1]
            assert all(texto.strip() for texto in r.descritores.values())

    def test_padrao_fixos_sao_0_a_4_e_margem_nao_e_avaliavel(self):
        rubrica = montar_rubrica(_carregar("questao_padrao.json"))
        margem, paragrafacao = rubrica[0], rubrica[1]

        assert margem.nome == "Respeito Margens"
        assert margem.conceito_maximo == 4
        assert margem.avaliavel_em_texto is False

        assert paragrafacao.nome == "Paragrafacao"
        assert paragrafacao.avaliavel_em_texto is True
        assert all(r.avaliavel_em_texto for r in rubrica[1:])

    @pytest.mark.parametrize(
        "arquivo", [a for a, (tipo, _, _) in MODALIDADES.items() if tipo != "padrao"]
    )
    def test_so_padrao_tem_quesito_nao_avaliavel(self, arquivo):
        assert all(r.avaliavel_em_texto for r in montar_rubrica(_carregar(arquivo)))

    def test_nao_aplica_preservado_do_yaml(self):
        rubrica = montar_rubrica(_carregar("questao_peca_apelacao.json"))
        por_nome = {r.nome: r for r in rubrica}
        assert por_nome["Retratacao"].nao_aplica == "Não se aplica"
        assert por_nome["Do Direito"].nao_aplica == "Não se aplica"
        assert por_nome["Qualificacao"].nao_aplica is None


# --------------------------------------------------------------------------- #
#                                     Pesos                                    #
# --------------------------------------------------------------------------- #


class TestPesosDoYaml:
    def test_yaml_versionado_tem_as_tres_modalidades(self):
        pesos = carregar_pesos()
        assert set(pesos) == {"padrao", "parecer", "peca"}
        for config in pesos.values():
            assert config["especifico"] > config["fixo"] > 0

    @pytest.mark.parametrize(
        ("arquivo", "fixo", "especifico"),
        [
            ("questao_padrao.json", 1.0, 3.0),
            ("questao_parecer.json", 0.5, 3.0),
            ("questao_peca_apelacao.json", 0.25, 3.0),
            ("questao_peca_recurso_extraordinario.json", 0.25, 3.0),
        ],
    )
    def test_pesos_aplicados_por_origem(self, arquivo, fixo, especifico):
        rubrica = montar_rubrica(_carregar(arquivo))
        overrides = carregar_pesos()[_carregar(arquivo).tipo_questao].get("overrides_fixos", {})
        for r in rubrica:
            if r.origem == OrigemQuesito.ESPECIFICO:
                assert r.peso == especifico
            elif normalizar_nome(r.nome) not in overrides:
                assert r.peso == fixo, r.nome

    def test_override_do_direito_na_peca(self):
        por_nome = {r.nome: r for r in montar_rubrica(_carregar("questao_peca_contestacao.json"))}
        assert por_nome["Do Direito"].peso == 1.0
        assert por_nome["Pedidos"].peso == 0.25

    def test_override_fundamentacao_juridica_no_parecer(self):
        por_nome = {r.nome: r for r in montar_rubrica(_carregar("questao_parecer.json"))}
        assert por_nome["Fundamentacao Juridica"].peso == 1.0
        assert por_nome["Ementa"].peso == 0.5

    def test_override_nao_vale_para_especifico_homonimo(self):
        q = _questao_sintetica(
            TipoQuestao.PECA,
            TipoPeca.CONTESTACAO,
            especificos=[QuesitoPergunta(nome="Do Direito", **_descritores_genericos())],
        )
        especifico = next(r for r in montar_rubrica(q) if r.origem == OrigemQuesito.ESPECIFICO)
        assert especifico.peso == 3.0

    @pytest.mark.parametrize(
        ("arquivo", "faixa"),
        [
            ("questao_padrao.json", (0.10, 0.20)),
            ("questao_parecer.json", (0.10, 0.20)),
            ("questao_peca_peticao_inicial.json", (0.10, 0.20)),
            ("questao_peca_contestacao.json", (0.10, 0.20)),
            ("questao_peca_apelacao.json", (0.10, 0.20)),
            ("questao_peca_agravo_instrumento.json", (0.10, 0.20)),
            ("questao_peca_recurso_especial.json", (0.10, 0.20)),
            ("questao_peca_recurso_extraordinario.json", (0.10, 0.20)),
        ],
    )
    def test_forma_pesa_entre_10_e_20_por_cento(self, arquivo, faixa):
        """A meta documentada no YAML, conferida contra a questão real."""
        avaliaveis = [r for r in montar_rubrica(_carregar(arquivo)) if r.avaliavel_em_texto]
        forma = sum(r.peso for r in avaliaveis if r.origem == OrigemQuesito.FIXO)
        total = sum(r.peso for r in avaliaveis)
        assert faixa[0] <= forma / total <= faixa[1], f"{forma / total:.1%}"

    def test_yaml_ausente_cai_para_peso_1_com_aviso(self, tmp_path, monkeypatch):
        carregar_pesos.cache_clear()
        monkeypatch.setattr(R, "CAMINHO_PESOS", tmp_path / "nao_existe.yaml")
        avisos: list[str] = []
        sink = R.logger.add(avisos.append, level="WARNING")
        try:
            rubrica = montar_rubrica(_carregar("questao_peca_apelacao.json"))
        finally:
            R.logger.remove(sink)
            carregar_pesos.cache_clear()
        assert all(r.peso == PESO_PADRAO for r in rubrica)
        assert any("Pesos da correção indisponíveis" in a for a in avisos)

    def test_yaml_com_peso_invalido_cai_para_1(self, tmp_path):
        arquivo = tmp_path / "pesos.yaml"
        arquivo.write_text(
            "modalidades:\n  peca:\n    fixo: -2\n    especifico: abc\n"
            "    overrides_fixos:\n      Do Direito: 5\n",
            encoding="utf-8",
        )
        pesos = carregar_pesos(arquivo)
        assert peso_quesito("peca", OrigemQuesito.FIXO, "Pedidos", pesos) == PESO_PADRAO
        assert peso_quesito("peca", OrigemQuesito.ESPECIFICO, "Tese", pesos) == PESO_PADRAO
        # A chave do override é normalizada no carregamento.
        assert peso_quesito("peca", OrigemQuesito.FIXO, "Do Direito", pesos) == 5.0

    def test_modalidade_ausente_no_yaml_cai_para_1(self):
        pesos = {"padrao": {"fixo": 1.0, "especifico": 3.0}}
        assert peso_quesito("parecer", OrigemQuesito.FIXO, "Ementa", pesos) == PESO_PADRAO

    def test_pesos_injetados_sobrepoem_o_yaml(self):
        pesos = {"padrao": {"fixo": 2.0, "especifico": 7.0}}
        rubrica = montar_rubrica(_carregar("questao_padrao.json"), pesos=pesos)
        assert {r.peso for r in rubrica if r.origem == OrigemQuesito.FIXO} == {2.0}
        assert {r.peso for r in rubrica if r.origem == OrigemQuesito.ESPECIFICO} == {7.0}


# --------------------------------------------------------------------------- #
#                            Casos-limite (sintéticos)                         #
# --------------------------------------------------------------------------- #


class TestCasosLimite:
    def test_quesito_sem_descritor_e_descartado_sem_renumerar(self):
        vazio = QuesitoPergunta(
            nome="Sem Critério",
            conceito_0="",
            conceito_1=" ",
            conceito_2="",
            conceito_3="",
            conceito_4="",
        )
        q = _questao_sintetica(
            TipoQuestao.PADRAO,
            especificos=[
                QuesitoPergunta(nome="A", **_descritores_genericos()),
                vazio,
                QuesitoPergunta(nome="C", **_descritores_genericos()),
            ],
        )
        especificos = [r for r in montar_rubrica(q) if r.origem == OrigemQuesito.ESPECIFICO]
        # E02 sumiu, mas E03 continua E03: o id aponta para a posição na questão.
        assert [(r.id, r.nome) for r in especificos] == [("E01", "A"), ("E03", "C")]

    def test_quesito_so_com_conceito_0_e_descartado(self):
        so_zero = QuesitoPergunta(
            nome="Só Zero",
            conceito_0="não fez",
            conceito_1="",
            conceito_2="",
            conceito_3="",
            conceito_4="",
        )
        q = _questao_sintetica(TipoQuestao.PADRAO, especificos=[so_zero])
        assert not [r for r in montar_rubrica(q) if r.origem == OrigemQuesito.ESPECIFICO]

    def test_escala_com_buraco_usa_a_maior_chave(self):
        # Descritor 3 vazio: a escala vai até 4 e o 3 simplesmente não é oferecido.
        q = _questao_sintetica(
            TipoQuestao.PADRAO,
            especificos=[
                QuesitoPergunta(
                    nome="Buraco",
                    conceito_0="a",
                    conceito_1="b",
                    conceito_2="c",
                    conceito_3="",
                    conceito_4="e",
                )
            ],
        )
        r = next(r for r in montar_rubrica(q) if r.origem == OrigemQuesito.ESPECIFICO)
        assert r.conceito_maximo == 4
        assert sorted(r.descritores) == [0, 1, 2, 4]

    def test_descritores_sao_aparados(self):
        q = _questao_sintetica(
            TipoQuestao.PADRAO,
            especificos=[
                QuesitoPergunta(
                    nome="X",
                    conceito_0="  zero  ",
                    conceito_1="um\n",
                    conceito_2="",
                    conceito_3="",
                    conceito_4="",
                )
            ],
        )
        r = next(r for r in montar_rubrica(q) if r.origem == OrigemQuesito.ESPECIFICO)
        assert r.descritores == {0: "zero", 1: "um"}
        assert r.binario

    def test_nao_aplica_em_branco_vira_none(self):
        fixo = QuesitoPergunta(
            nome="Pedidos",
            nao_aplica="   ",
            conceito_0="não",
            conceito_1="sim",
            conceito_2="",
            conceito_3="",
            conceito_4="",
        )
        q = _questao_sintetica(TipoQuestao.PECA, TipoPeca.APELACAO, fixos=[fixo])
        assert montar_rubrica(q)[0].nao_aplica is None

    def test_margem_especifica_continua_avaliavel(self):
        """Margem de preferência (licitação) é tese jurídica, não a folha manuscrita."""
        q = _questao_sintetica(
            TipoQuestao.PADRAO,
            especificos=[QuesitoPergunta(nome="Margem de Preferência", **_descritores_genericos())],
        )
        r = next(r for r in montar_rubrica(q) if r.origem == OrigemQuesito.ESPECIFICO)
        assert r.avaliavel_em_texto is True

    @pytest.mark.parametrize("nome", ["Margens", "Respeito às MARGENS", "margem_lateral"])
    def test_variantes_de_margem_no_fixo(self, nome):
        fixo = QuesitoPergunta(nome=nome, **_descritores_genericos())
        q = _questao_sintetica(TipoQuestao.PADRAO, fixos=[fixo])
        assert montar_rubrica(q)[0].avaliavel_em_texto is False

    def test_fixo_com_marg_dentro_de_outra_palavra_e_avaliavel(self):
        fixo = QuesitoPergunta(nome="Marginalidade Social", **_descritores_genericos())
        q = _questao_sintetica(TipoQuestao.PADRAO, fixos=[fixo])
        assert montar_rubrica(q)[0].avaliavel_em_texto is True

    @pytest.mark.parametrize(
        "peca",
        [TipoPeca.PETICAO_INICIAL, TipoPeca.AGRAVO_INSTRUMENTO, TipoPeca.RECURSO_ESPECIAL],
    )
    def test_fixos_do_yaml_viram_binarios(self, peca):
        """Mesma conversão a partir do loader, sem depender de saída gerada."""
        q = _questao_sintetica(TipoQuestao.PECA, peca)
        fixos = [r for r in montar_rubrica(q) if r.origem == OrigemQuesito.FIXO]
        assert len(fixos) == len(q.quesitos_fixos)
        assert all(r.binario for r in fixos)

    def test_nomes_acentuados_do_yaml_mantem_pesos_e_margem(self):
        """Os nomes de exibição vêm acentuados do YAML; override e margem casam igual."""
        padrao = montar_rubrica(_questao_sintetica(TipoQuestao.PADRAO))
        assert [r.nome for r in padrao[:2]] == ["Respeito às Margens", "Paragrafação"]
        assert padrao[0].avaliavel_em_texto is False

        parecer = {r.nome: r for r in montar_rubrica(_questao_sintetica(TipoQuestao.PARECER))}
        assert parecer["Fundamentação Jurídica"].peso == 1.0
        assert parecer["Cabeçalho"].peso == 0.5

    def test_questao_sem_quesitos_devolve_lista_vazia(self):
        q = _questao_sintetica(TipoQuestao.PADRAO, especificos=[], fixos=[])
        assert montar_rubrica(q) == []


class TestNormalizarNome:
    @pytest.mark.parametrize(
        ("nome", "esperado"),
        [
            ("Fundamentação Jurídica", "fundamentacao_juridica"),
            ("Do Direito", "do_direito"),
            ("do_direito", "do_direito"),
            ("  Respeito às MARGENS!! ", "respeito_as_margens"),
            ("Art. 105, III, CF", "art_105_iii_cf"),
        ],
    )
    def test_normaliza(self, nome, esperado):
        assert normalizar_nome(nome) == esperado
