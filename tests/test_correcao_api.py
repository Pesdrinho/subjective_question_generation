"""
Rotas de correção: contrato HTTP, sem LLM.

O corretor é substituído por um falso; o que se testa é a resolução da questão
(repositório ou payload), a extração do arquivo e os códigos de erro — tudo o
que precisa falhar ANTES de qualquer chamada paga ao modelo.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from subjective_question_generation import api as api_module
from subjective_question_generation.grading import grader
from subjective_question_generation.grading.models import ResultadoCorrecao
from subjective_question_generation.grading.repositorio import salvar_questao
from subjective_question_generation.models.schemas import QuestaoJuridica

pytestmark = pytest.mark.unit

FIXTURES = Path(__file__).parent / "fixtures" / "correcao"
RESPOSTA = "A prerrogativa de foro dos magistrados vitalícios protege a jurisdição.\n" * 5


def _questao() -> QuestaoJuridica:
    return QuestaoJuridica.model_validate(
        json.loads((FIXTURES / "questao_padrao.json").read_text("utf-8"))
    )


@pytest.fixture
def cliente(monkeypatch, tmp_path):
    monkeypatch.setenv("QUESTOES_DIR", str(tmp_path / "questoes"))
    monkeypatch.setenv("OUTPUTS_DIR", str(tmp_path / "vazio"))
    monkeypatch.setenv("CORRECOES_DIR", str(tmp_path / "correcoes"))
    chamadas = []

    async def corretor_falso(questao, resposta, **kwargs):
        chamadas.append({"questao": questao, "resposta": resposta, **kwargs})
        return ResultadoCorrecao(
            id_correcao="corr_teste",
            id_questao=questao.id_questao,
            status="success",
            origem_questao=kwargs.get("origem_questao", "repositorio"),
            disciplina=questao.disciplina,
            tipo_questao=str(questao.tipo_questao),
            resumo_geral="ok",
        )

    monkeypatch.setattr(grader, "corrigir_resposta", corretor_falso)
    c = TestClient(api_module.app)
    c.chamadas = chamadas
    return c


class TestCorrigirQuestao:
    def test_questao_do_repositorio_e_arquivo_txt(self, cliente):
        questao = _questao()
        salvar_questao(questao)
        r = cliente.post(
            "/corrigir-questao",
            data={"id_questao": questao.id_questao},
            files={"arquivo": ("resposta.txt", io.BytesIO(RESPOSTA.encode()), "text/plain")},
        )
        assert r.status_code == 200, r.text
        corpo = r.json()
        assert corpo["id_questao"] == questao.id_questao
        assert corpo["origem_questao"] == "repositorio"
        assert cliente.chamadas[0]["resposta"].formato.value == "txt"

    def test_texto_em_campo_de_formulario(self, cliente):
        questao = _questao()
        salvar_questao(questao)
        r = cliente.post(
            "/corrigir-questao",
            data={"id_questao": questao.id_questao, "texto_resposta": RESPOSTA},
        )
        assert r.status_code == 200, r.text
        assert cliente.chamadas[0]["resposta"].formato.value == "texto"

    def test_questao_no_payload_aceita_json_de_outputs(self, cliente):
        questao = _questao()
        envelope = {"timestamp": "x", "questao_juridica": questao.model_dump(mode="json")}
        r = cliente.post(
            "/corrigir-questao",
            data={
                "id_questao": questao.id_questao,
                "texto_resposta": RESPOSTA,
                "questao_json": json.dumps(envelope),
            },
        )
        assert r.status_code == 200, r.text
        assert r.json()["origem_questao"] == "payload"

    def test_questao_inexistente_404(self, cliente):
        r = cliente.post(
            "/corrigir-questao",
            data={"id_questao": "questao_padrao_naoexiste_1", "texto_resposta": RESPOSTA},
        )
        assert r.status_code == 404
        assert "questao_json" in r.json()["detail"]
        assert not cliente.chamadas

    def test_id_malicioso_400(self, cliente):
        r = cliente.post(
            "/corrigir-questao",
            data={"id_questao": "../../etc/passwd", "texto_resposta": RESPOSTA},
        )
        assert r.status_code == 400
        assert not cliente.chamadas

    def test_id_divergente_do_payload_422(self, cliente):
        questao = _questao()
        r = cliente.post(
            "/corrigir-questao",
            data={
                "id_questao": "outro_id",
                "texto_resposta": RESPOSTA,
                "questao_json": questao.model_dump_json(),
            },
        )
        assert r.status_code == 422

    def test_questao_json_invalido_422(self, cliente):
        r = cliente.post(
            "/corrigir-questao",
            data={"id_questao": "x", "texto_resposta": RESPOSTA, "questao_json": "{nao json"},
        )
        assert r.status_code == 422

    def test_sem_resposta_400(self, cliente):
        questao = _questao()
        salvar_questao(questao)
        r = cliente.post("/corrigir-questao", data={"id_questao": questao.id_questao})
        assert r.status_code == 400
        assert not cliente.chamadas

    def test_formato_nao_suportado_415(self, cliente):
        questao = _questao()
        salvar_questao(questao)
        r = cliente.post(
            "/corrigir-questao",
            data={"id_questao": questao.id_questao},
            files={"arquivo": ("resposta.png", io.BytesIO(b"\x89PNG\r\n"), "image/png")},
        )
        assert r.status_code == 415


class TestRotasAuxiliares:
    def test_listar_e_obter_questao(self, cliente):
        questao = _questao()
        salvar_questao(questao)
        lista = cliente.get("/questoes").json()
        assert lista["total"] == 1
        assert lista["questoes"][0]["id_questao"] == questao.id_questao

        completa = cliente.get(f"/questoes/{questao.id_questao}")
        assert completa.status_code == 200
        assert completa.json()["padrao_resposta"] == questao.padrao_resposta

    def test_correcao_inexistente_404(self, cliente):
        assert cliente.get("/correcoes/corr_naoexiste").status_code == 404

    def test_async_valida_antes_de_aceitar(self, cliente):
        r = cliente.post(
            "/corrigir-questao-async",
            data={"id_questao": "questao_padrao_naoexiste_1", "texto_resposta": RESPOSTA},
        )
        assert r.status_code == 404

    def test_async_aceita_e_conclui(self, cliente):
        questao = _questao()
        salvar_questao(questao)
        r = cliente.post(
            "/corrigir-questao-async",
            data={"id_questao": questao.id_questao, "texto_resposta": RESPOSTA},
        )
        assert r.status_code == 200
        task_id = r.json()["task_id"]
        # TestClient executa as BackgroundTasks antes de devolver a resposta
        status = cliente.get(f"/correcoes/status/{task_id}").json()
        assert status["status"] == "concluida"
        assert status["id_correcao"] == "corr_teste"
