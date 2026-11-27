"""
Testes do repositório de questões em arquivo.

O repositório é o que liga a geração à correção: se `obter_questao` não acha a
questão, a correção não tem espelho. Por isso os cenários cobrem os dois
lugares (repositório e legado `questao_output_*.json`), a migração preguiçosa
entre eles e os arquivos ruins que um volume de produção acaba acumulando.

As questões vêm de `tests/fixtures/correcao/`, que são saídas reais do fluxo —
inclusive os quesitos binários com `conceito_2..4` vazios.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from subjective_question_generation.grading import repositorio
from subjective_question_generation.grading.repositorio import (
    listar_questoes,
    obter_questao,
    salvar_questao,
)
from subjective_question_generation.models.schemas import QuestaoJuridica

pytestmark = pytest.mark.unit

FIXTURES = Path(__file__).parent / "fixtures" / "correcao"


def _dados(nome: str = "questao_padrao") -> dict:
    return json.loads((FIXTURES / f"{nome}.json").read_text("utf-8"))


def _gravar_legado(diretorio: Path, questao: dict, carimbo: str) -> Path:
    """Arquivo no formato que `_salvar_output_json` do fluxo produz."""
    caminho = diretorio / f"questao_output_{carimbo}.json"
    envelope = {
        "timestamp": carimbo,
        "tempo_execucao": 12.3,
        "questao_juridica": questao,
        "metadata": {"fluxo": "questao_flow_langgraph"},
    }
    caminho.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
    return caminho


@pytest.fixture
def dirs(tmp_path, monkeypatch):
    questoes = tmp_path / "outputs" / "questoes"
    legado = tmp_path / "outputs"
    legado.mkdir()
    monkeypatch.setenv("QUESTOES_DIR", str(questoes))
    monkeypatch.setenv("OUTPUTS_DIR", str(legado))
    repositorio.limpar_cache()
    yield questoes, legado
    repositorio.limpar_cache()


class TestSalvarEObter:
    def test_salvar_e_obter_round_trip(self, dirs):
        questoes, _ = dirs
        questao = QuestaoJuridica.model_validate(_dados("questao_peca_apelacao"))

        caminho = salvar_questao(questao)

        assert caminho == questoes / f"{questao.id_questao}.json"
        gravado = json.loads(caminho.read_text("utf-8"))
        assert gravado["id_questao"] == questao.id_questao
        assert "questao_juridica" not in gravado  # só a questão, sem envelope
        assert obter_questao(questao.id_questao) == questao

    def test_aceita_dict(self, dirs):
        dados = _dados("questao_parecer")
        salvar_questao(dados)
        obtida = obter_questao(dados["id_questao"])
        assert obtida is not None
        assert obtida.tipo_questao == "parecer"  # use_enum_values: volta como str

    def test_quesitos_binarios_com_conceitos_vazios_sobrevivem(self, dirs):
        dados = _dados("questao_peca_apelacao")
        assert any(q["conceito_2"] == "" for q in dados["quesitos_fixos"])
        salvar_questao(dados)
        obtida = obter_questao(dados["id_questao"])
        assert obtida is not None
        assert obtida.quesitos_fixos == QuestaoJuridica.model_validate(dados).quesitos_fixos

    def test_dict_fora_do_schema_e_recusado(self, dirs):
        with pytest.raises(ValueError):
            salvar_questao({"id_questao": "sem_o_resto"})

    def test_escrita_atomica_nao_deixa_temporario(self, dirs):
        questoes, _ = dirs
        salvar_questao(_dados())
        salvar_questao(_dados())  # sobrescreve
        assert [p.name for p in questoes.iterdir()] == [f"{_dados()['id_questao']}.json"]

    def test_inexistente_devolve_none(self, dirs):
        assert obter_questao("questao_que_nao_existe") is None


class TestIdInvalido:
    @pytest.mark.parametrize(
        "id_malicioso",
        ["../etc/passwd", "..", "a/b", "a\\b", "", "x" * 129, "id com espaço", "id.json"],
    )
    def test_obter_recusa(self, dirs, id_malicioso):
        with pytest.raises(ValueError):
            obter_questao(id_malicioso)

    def test_salvar_recusa(self, dirs):
        dados = _dados()
        dados["id_questao"] = "../../fora"
        with pytest.raises(ValueError):
            salvar_questao(dados)


class TestLegado:
    def test_encontra_no_legado_e_migra(self, dirs):
        questoes, legado = dirs
        dados = _dados()
        _gravar_legado(legado, dados, "20260820_180056")

        obtida = obter_questao(dados["id_questao"])

        assert obtida is not None
        assert obtida.id_questao == dados["id_questao"]
        assert (questoes / f"{dados['id_questao']}.json").is_file()

    def test_falha_na_migracao_nao_impede_a_leitura(self, dirs, monkeypatch):
        _, legado = dirs
        dados = _dados()
        _gravar_legado(legado, dados, "20260820_180056")

        def falhar(_questao):
            raise OSError("disco cheio")

        monkeypatch.setattr(repositorio, "salvar_questao", falhar)
        assert obter_questao(dados["id_questao"]) is not None

    def test_arquivo_novo_no_legado_e_visto_sem_limpar_cache(self, dirs):
        _, legado = dirs
        _gravar_legado(legado, _dados("questao_padrao"), "20260820_100000")
        assert obter_questao(_dados("questao_padrao")["id_questao"]) is not None

        # Mesmo que o mtime do diretório não mude (granularidade grosseira), o
        # id ausente do índice força uma reconstrução.
        mtime = legado.stat().st_mtime_ns
        dados = _dados("questao_parecer")
        _gravar_legado(legado, dados, "20260820_110000")
        os.utime(legado, ns=(mtime, mtime))

        assert obter_questao(dados["id_questao"]) is not None

    def test_arquivo_corrompido_e_ignorado(self, dirs):
        _, legado = dirs
        (legado / "questao_output_20260101_000000.json").write_text("{ não é json")
        (legado / "questao_output_20260101_000001.json").write_text("[1, 2, 3]")
        (legado / "questao_output_20260101_000002.json").write_bytes(b"\xff\xfe\x00lixo")
        dados = _dados()
        _gravar_legado(legado, dados, "20260820_180056")

        assert obter_questao(dados["id_questao"]) is not None

    def test_copia_corrompida_no_repositorio_cai_para_o_legado(self, dirs):
        questoes, legado = dirs
        dados = _dados()
        questoes.mkdir(parents=True)
        (questoes / f"{dados['id_questao']}.json").write_text("{ truncado")
        _gravar_legado(legado, dados, "20260820_180056")

        obtida = obter_questao(dados["id_questao"])

        assert obtida is not None
        # A migração substitui a cópia ruim pela boa.
        reparado = json.loads((questoes / f"{dados['id_questao']}.json").read_text("utf-8"))
        assert reparado["id_questao"] == dados["id_questao"]

    def test_questao_fora_do_schema_no_legado_devolve_none(self, dirs):
        _, legado = dirs
        _gravar_legado(legado, {"id_questao": "questao_incompleta"}, "20260820_180056")
        assert obter_questao("questao_incompleta") is None

    def test_arquivo_com_id_diferente_do_nome_e_ignorado(self, dirs):
        questoes, _ = dirs
        questoes.mkdir(parents=True)
        dados = _dados()
        (questoes / "outro_id.json").write_text(json.dumps(dados), encoding="utf-8")
        assert obter_questao("outro_id") is None

    def test_diretorio_legado_inexistente(self, dirs, monkeypatch, tmp_path):
        monkeypatch.setenv("OUTPUTS_DIR", str(tmp_path / "nao_existe"))
        assert obter_questao("qualquer_id") is None
        assert listar_questoes() == []


class TestListar:
    def test_une_repositorio_e_legado_sem_duplicar(self, dirs):
        _, legado = dirs
        padrao, parecer, peca = (
            _dados("questao_padrao"),
            _dados("questao_parecer"),
            _dados("questao_peca_apelacao"),
        )
        salvar_questao(padrao)
        _gravar_legado(legado, padrao, "20260820_100000")  # mesma questão nos dois
        _gravar_legado(legado, parecer, "20260820_110000")
        _gravar_legado(legado, peca, "20260820_120000")
        (legado / "questao_output_20260820_130000.json").write_text("corrompido")

        resumos = listar_questoes()

        ids = [r["id_questao"] for r in resumos]
        assert sorted(ids) == sorted(
            [padrao["id_questao"], parecer["id_questao"], peca["id_questao"]]
        )
        timestamps = [r["timestamp_criacao"] for r in resumos]
        assert timestamps == sorted(timestamps, reverse=True)

    def test_campos_do_resumo(self, dirs):
        peca = _dados("questao_peca_apelacao")
        salvar_questao(peca)

        [resumo] = listar_questoes()

        assert set(resumo) == {
            "id_questao",
            "disciplina",
            "tipo_questao",
            "tipo_peca",
            "timestamp_criacao",
            "primeira_pergunta",
        }
        assert resumo["tipo_questao"] == "peca"
        assert resumo["tipo_peca"] == peca["tipo_peca"]
        assert len(resumo["primeira_pergunta"]) <= 200

    def test_filtros_e_limite(self, dirs):
        for nome in ("questao_padrao", "questao_parecer", "questao_peca_apelacao"):
            salvar_questao(_dados(nome))

        assert len(listar_questoes(limite=2)) == 2
        assert listar_questoes(limite=0) == []
        [peca] = listar_questoes(tipo_questao="PECA")
        assert peca["tipo_questao"] == "peca"
        disciplina = _dados("questao_parecer")["disciplina"]
        [parecer] = listar_questoes(disciplina=disciplina.upper())
        assert parecer["disciplina"] == disciplina
