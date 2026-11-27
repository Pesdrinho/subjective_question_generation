"""
Orquestrador da correção, com o modelo substituído por um falso.

Sem rede e sem LLM: o que se testa aqui é o que o CÓDIGO garante em volta do
modelo — a nota é aritmética, quesito que falha sai da nota sem derrubar a
correção, trecho inventado pelo corretor é marcado, conceito fora da rubrica é
ajustado, e a devolutiva só é pedida depois dos conceitos.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from subjective_question_generation.grading import grader
from subjective_question_generation.grading.extracao import extrair_resposta
from subjective_question_generation.grading.models import SituacaoQuesito
from subjective_question_generation.models.schemas import QuestaoJuridica

pytestmark = pytest.mark.unit

FIXTURES = Path(__file__).parent / "fixtures" / "correcao"

RESPOSTA_PADRAO = """\
A prerrogativa de foro dos magistrados vitalícios está prevista no art. 105, I, "a", da
Constituição Federal e protege a independência da jurisdição, não o mandato.

Por isso, a ausência de vínculo funcional não basta para deslocar a competência ao primeiro
grau. O STJ, na Corte Especial, mantém sua competência mesmo para crimes comuns.

Quanto aos parlamentares, a AP 937 restringiu o foro aos crimes cometidos no cargo e em razão
dele, mas esse precedente não se estende automaticamente aos cargos vitalícios.

Conclui-se que o tratamento diferenciado se justifica pela preservação da hierarquia do
Judiciário e pela imparcialidade dos julgamentos.
"""


def _questao(nome: str) -> QuestaoJuridica:
    return QuestaoJuridica.model_validate(json.loads((FIXTURES / nome).read_text("utf-8")))


class LLMFalso:
    """
    Responde conforme a etapa: checklist dos fixos, quesito específico ou
    devolutiva. Registra a ordem das chamadas para os testes inspecionarem.
    """

    def __init__(self, respostas_quesito=None, falhar_em=(), checklist=None):
        self.chamadas: list[str] = []
        self.respostas_quesito = respostas_quesito or {}
        self.falhar_em = set(falhar_em)
        self.checklist = checklist

    def __call__(self, _llm, mensagens, etapa):
        self.chamadas.append(etapa)
        if etapa in self.falhar_em:
            raise ValueError("bad request: falha simulada")
        prompt = mensagens[-1].content
        if etapa == "correcao_fixos":
            ids = re.findall(r"^\[(F\d+)\]", prompt, flags=re.M)
            dados = self.checklist or {
                "peca_identificada": "Questão discursiva",
                "peca_adequada": True,
                "itens": [
                    {
                        "id": i,
                        "justificativa": "Parágrafos bem distribuídos.",
                        "apontamentos": [],
                        "conceito": 3,
                    }
                    for i in ids
                ],
            }
        elif etapa == "correcao_feedback":
            dados = {
                "resumo_geral": "Você identificou a tese central.",
                "principais_erros": ["[E01 · L004] Faltou citar o Inq 1937."],
                "pontos_fortes": ["Tese correta."],
                "recomendacoes_estudo": ["Revisar o Tema 1147 do STF."],
            }
        else:
            id_quesito = etapa.removeprefix("correcao_")
            dados = self.respostas_quesito.get(
                id_quesito,
                {
                    "elementos_esperados": [
                        {
                            "elemento": "Fundamento constitucional",
                            "status": "presente",
                            "linhas": [1],
                            "evidencia": "está prevista no art. 105, I",
                        }
                    ],
                    "justificativa": "Trouxe o fundamento, sem o precedente.",
                    "apontamentos": [
                        {
                            "tipo": "omissao",
                            "gravidade": "relevante",
                            "linhas": [],
                            "trecho_resposta": None,
                            "trecho_espelho": "Inquérito 1937",
                            "descricao": "Não citou o precedente da Corte Especial.",
                            "como_corrigir": "Citar o Inq 1937 do STJ.",
                        },
                        {
                            "tipo": "acerto",
                            "gravidade": "menor",
                            # linha errada de propósito: o trecho está na L004
                            "linhas": [9],
                            "trecho_resposta": "a ausência de vínculo funcional não basta",
                            "descricao": "Tese central correta.",
                            "como_corrigir": "",
                        },
                    ],
                    "nao_aplica": False,
                    "conceito": 2,
                    "confianca": "media",
                },
            )
        return SimpleNamespace(content=json.dumps(dados, ensure_ascii=False))


@pytest.fixture(autouse=True)
def _ambiente(monkeypatch, tmp_path):
    monkeypatch.setenv("CORRECOES_DIR", str(tmp_path / "correcoes"))
    monkeypatch.setattr(grader, "TENTATIVAS_LLM", 2)

    async def _sem_espera(_segundos):
        return None

    monkeypatch.setattr(grader.asyncio, "sleep", _sem_espera)


def _instalar(monkeypatch, falso: LLMFalso) -> LLMFalso:
    monkeypatch.setattr(grader, "invocar_com_medicao", falso)
    monkeypatch.setattr(grader, "_llm", lambda: object())
    return falso


async def _corrigir(questao, texto=RESPOSTA_PADRAO):
    resposta = extrair_resposta(None, None, texto=texto)
    return await grader.corrigir_resposta(questao, resposta, verificar_vigencia=False)


class TestFluxoCompleto:
    async def test_corrige_questao_padrao(self, monkeypatch):
        falso = _instalar(monkeypatch, LLMFalso())
        resultado = await _corrigir(_questao("questao_padrao.json"))

        assert resultado.status == "success"
        assert resultado.nota is not None
        assert 0 < resultado.nota.nota_final <= 10
        # devolutiva é a última chamada — depois de todos os conceitos
        assert falso.chamadas[-1] == "correcao_feedback"
        assert resultado.principais_erros == ["[E01 · L004] Faltou citar o Inq 1937."]

        por_id = {q.id: q for q in resultado.quesitos}
        # margem não se mede em texto digitado
        margem = next(q for q in resultado.quesitos if "marge" in q.nome.lower())
        assert margem.situacao == SituacaoQuesito.NAO_AVALIAVEL
        assert margem.conceito is None
        assert por_id["E01"].conceito == 2
        assert por_id["E01"].descritor_atribuido

    async def test_trecho_do_corretor_e_conferido_e_linha_corrigida(self, monkeypatch):
        _instalar(monkeypatch, LLMFalso())
        resultado = await _corrigir(_questao("questao_padrao.json"))
        acerto = next(
            ap for ap in resultado.quesitos[-1].apontamentos if ap.tipo.value == "acerto"
        )
        assert acerto.trecho_verificado is True
        assert acerto.linhas == [4]

    async def test_trecho_inventado_e_marcado(self, monkeypatch):
        inventado = {
            "E01": {
                "justificativa": "x",
                "apontamentos": [
                    {
                        "tipo": "erro_juridico",
                        "gravidade": "critica",
                        "linhas": [2],
                        "trecho_resposta": "o prazo prescricional é trienal conforme o CC",
                        "descricao": "Prazo errado.",
                        "como_corrigir": "Quinquenal.",
                    }
                ],
                "conceito": 1,
            }
        }
        _instalar(monkeypatch, LLMFalso(respostas_quesito=inventado))
        resultado = await _corrigir(_questao("questao_padrao.json"))
        ap = next(q for q in resultado.quesitos if q.id == "E01").apontamentos[0]
        assert ap.trecho_verificado is False
        assert any(s.codigo == "trecho_nao_localizado" for s in resultado.sinalizacoes)


class TestDegradacao:
    async def test_quesito_que_falha_sai_da_nota_sem_derrubar(self, monkeypatch):
        _instalar(monkeypatch, LLMFalso(falhar_em={"correcao_E01"}))
        resultado = await _corrigir(_questao("questao_padrao.json"))

        e01 = next(q for q in resultado.quesitos if q.id == "E01")
        assert e01.situacao == SituacaoQuesito.FALHOU
        assert e01.motivo_falha
        assert resultado.status == "partial"
        assert resultado.nota is not None

    async def test_devolutiva_cai_no_fallback_deterministico(self, monkeypatch):
        _instalar(monkeypatch, LLMFalso(falhar_em={"correcao_feedback"}))
        resultado = await _corrigir(_questao("questao_padrao.json"))
        assert resultado.status == "success"
        assert "automaticamente" in resultado.resumo_geral
        assert any("Inq 1937" in e or "precedente" in e for e in resultado.principais_erros)

    async def test_tudo_falha_vira_error(self, monkeypatch):
        questao = _questao("questao_padrao.json")
        falhas = {"correcao_fixos"} | {
            f"correcao_E{i:02d}" for i in range(1, len(questao.quesitos_especificos) + 1)
        }
        _instalar(monkeypatch, LLMFalso(falhar_em=falhas))
        resultado = await _corrigir(questao)
        assert resultado.status == "error"
        assert resultado.nota is None

    async def test_saida_invalida_e_repetida(self, monkeypatch):
        falso = LLMFalso()
        original = falso.__call__
        tentativas = {"n": 0}

        def _primeira_quebrada(llm, mensagens, etapa):
            if etapa == "correcao_E01" and tentativas["n"] == 0:
                tentativas["n"] += 1
                falso.chamadas.append(etapa)
                return SimpleNamespace(content="Claro! Segue a análise: {conceito: 3")
            return original(llm, mensagens, etapa)

        monkeypatch.setattr(grader, "invocar_com_medicao", _primeira_quebrada)
        monkeypatch.setattr(grader, "_llm", lambda: object())
        resultado = await _corrigir(_questao("questao_padrao.json"))
        e01 = next(q for q in resultado.quesitos if q.id == "E01")
        assert e01.situacao == SituacaoQuesito.AVALIADO
        assert falso.chamadas.count("correcao_E01") == 2


class TestValidacaoPorCodigo:
    async def test_conceito_fora_da_rubrica_e_ajustado(self, monkeypatch):
        fora = {"E01": {"justificativa": "excelente", "apontamentos": [], "conceito": 7}}
        _instalar(monkeypatch, LLMFalso(respostas_quesito=fora))
        resultado = await _corrigir(_questao("questao_padrao.json"))
        e01 = next(q for q in resultado.quesitos if q.id == "E01")
        assert e01.conceito == e01.conceito_maximo

    async def test_nao_aplica_em_quesito_que_nao_preve_sai_da_nota(self, monkeypatch):
        na = {"E01": {"justificativa": "n/a", "nao_aplica": True, "conceito": None}}
        _instalar(monkeypatch, LLMFalso(respostas_quesito=na))
        resultado = await _corrigir(_questao("questao_padrao.json"))
        e01 = next(q for q in resultado.quesitos if q.id == "E01")
        assert e01.situacao == SituacaoQuesito.FALHOU
        assert any(s.codigo == "quesito_desconsiderado" for s in resultado.sinalizacoes)

    async def test_enum_com_caixa_e_sinonimo_e_normalizado(self, monkeypatch):
        variado = {
            "E01": {
                "justificativa": "x",
                "apontamentos": [
                    {
                        "tipo": "Omissão",
                        "gravidade": "CRÍTICA",
                        "linhas": ["L003", "4"],
                        "descricao": "faltou",
                        "como_corrigir": "pôr",
                    }
                ],
                "conceito": "2",
                "confianca": "Média",
            }
        }
        _instalar(monkeypatch, LLMFalso(respostas_quesito=variado))
        resultado = await _corrigir(_questao("questao_padrao.json"))
        e01 = next(q for q in resultado.quesitos if q.id == "E01")
        assert e01.conceito == 2
        ap = e01.apontamentos[0]
        assert ap.tipo.value == "omissao"
        assert ap.gravidade.value == "critica"
        assert ap.linhas == [3, 4]


class TestPeca:
    async def test_peca_inadequada_vira_sinalizacao(self, monkeypatch):
        questao = _questao("questao_peca_apelacao.json")
        checklist = {
            "peca_identificada": "Agravo de instrumento",
            "peca_adequada": False,
            "observacao_estrutura": "Redigiu agravo contra sentença.",
            "itens": [],
        }
        _instalar(monkeypatch, LLMFalso(checklist=checklist))
        resultado = await _corrigir(questao)
        assert any(s.codigo == "peca_inadequada" for s in resultado.sinalizacoes)
        # itens omitidos pelo checklist viram falha individual, não queda geral
        fixos = [q for q in resultado.quesitos if q.origem.value == "fixo"]
        assert fixos and all(q.situacao == SituacaoQuesito.FALHOU for q in fixos)
        assert resultado.nota is not None  # os específicos ainda contam

    async def test_checklist_recebe_todos_os_fixos(self, monkeypatch):
        questao = _questao("questao_peca_apelacao.json")
        capturado = {}

        falso = LLMFalso()
        original = falso.__call__

        def _espiao(llm, mensagens, etapa):
            if etapa == "correcao_fixos":
                capturado["prompt"] = mensagens[-1].content
            return original(llm, mensagens, etapa)

        monkeypatch.setattr(grader, "invocar_com_medicao", _espiao)
        monkeypatch.setattr(grader, "_llm", lambda: object())
        await _corrigir(questao)
        ids = re.findall(r"^\[(F\d+)\]", capturado["prompt"], flags=re.M)
        assert len(ids) == len(questao.quesitos_fixos)


class TestSinaisDeterministicos:
    async def test_copia_do_enunciado_e_sinalizada(self, monkeypatch):
        _instalar(monkeypatch, LLMFalso())
        questao = _questao("questao_padrao.json")
        resultado = await _corrigir(questao, texto=questao.texto_apoio)
        assert any(s.codigo == "copia_do_enunciado" for s in resultado.sinalizacoes)

    async def test_resposta_curta_e_sinalizada(self, monkeypatch):
        _instalar(monkeypatch, LLMFalso())
        resultado = await _corrigir(
            _questao("questao_padrao.json"), texto="O foro se mantém no STJ."
        )
        assert any(s.codigo == "resposta_muito_curta" for s in resultado.sinalizacoes)

    async def test_citacoes_do_aluno_sao_extraidas(self, monkeypatch):
        _instalar(monkeypatch, LLMFalso())
        resultado = await _corrigir(_questao("questao_padrao.json"))
        textos = " ".join(c.texto for c in resultado.citacoes_aluno)
        assert "105" in textos


class TestPersistencia:
    async def test_correcao_e_gravada_e_relida(self, monkeypatch):
        _instalar(monkeypatch, LLMFalso())
        resultado = await _corrigir(_questao("questao_padrao.json"))
        salvo = grader.obter_correcao(resultado.id_correcao)
        assert salvo["correcao"]["id_correcao"] == resultado.id_correcao
        assert "prerrogativa de foro" in salvo["resposta_texto"]

    def test_id_malicioso_e_recusado(self):
        with pytest.raises(ValueError):
            grader.obter_correcao("../../etc/passwd")


class TestExtracaoDeJson:
    @pytest.mark.parametrize(
        "bruto",
        [
            '{"a": 1}',
            '```json\n{"a": 1}\n```',
            'Segue:\n{"a": 1}\nFim.',
            '[{"a": 1}]',
        ],
    )
    def test_tolerancias(self, bruto):
        assert grader._extrair_json(bruto) == {"a": 1}

    def test_sem_json_levanta(self):
        with pytest.raises(grader.SaidaInvalida):
            grader._extrair_json("não sei responder")
