"""O comando de peça e parecer não pode entregar o que deve ser tratado."""

import importlib

import pytest

from subjective_question_generation.models.schemas import FlowState, TipoPeca, TipoQuestao
from subjective_question_generation.question_config.prompt_selector import prompt_selector

etapa = importlib.import_module("subjective_question_generation.flow.etapas.gerar_perguntas")


def get_prompts_for_question(tipo_questao, tipo_peca):
    return prompt_selector.obter_prompts_completos(tipo_questao, tipo_peca)


class TestAparaComando:
    @pytest.mark.parametrize(
        "bruto, esperado",
        [
            (
                # Caso real que motivou a regra.
                "Na qualidade de Advogado da mineradora ré, redija a peça processual cabível para a "
                "defesa dos interesses da empresa, abordando toda a matéria de defesa pertinente, "
                "tanto de natureza processual quanto de mérito, inclusive no que tange aos "
                "pressupostos da gratuidade judiciária, às questões prejudiciais, ao ônus da prova.",
                "Na qualidade de Advogado da mineradora ré, redija a peça processual cabível para a "
                "defesa dos interesses da empresa.",
            ),
            (
                "Na qualidade de advogado de Ricardo Silva, interponha o recurso cabível contra a "
                "sentença denegatória proferida pelo juízo de primeiro grau. Em sua peça processual, "
                "apresente as preliminares de nulidade pertinentes.",
                "Na qualidade de advogado de Ricardo Silva, interponha o recurso cabível contra a "
                "sentença denegatória proferida pelo juízo de primeiro grau.",
            ),
            (
                "Na qualidade de Procurador do Estado, interponha o recurso cabível, requerendo a "
                "atribuição de efeito suspensivo e a reforma da decisão.",
                "Na qualidade de Procurador do Estado, interponha o recurso cabível.",
            ),
            (
                "Na qualidade de Procurador do Município, ajuíze a medida judicial cabível para a "
                "defesa do patrimônio público, bem como formule os pedidos de tutela.",
                "Na qualidade de Procurador do Município, ajuíze a medida judicial cabível para a "
                "defesa do patrimônio público.",
            ),
            (
                "Na qualidade de Procurador do Estado, emita parecer jurídico sobre a consulta, "
                "abordando obrigatoriamente: (a) a retroatividade; (b) a prescrição.",
                "Na qualidade de Procurador do Estado, emita parecer jurídico sobre a consulta.",
            ),
        ],
    )
    def test_corta_o_direcionamento(self, bruto, esperado):
        assert etapa.aparar_comando(bruto) == esperado

    @pytest.mark.parametrize(
        "limpo",
        [
            "Na qualidade de Procurador do Estado, interponha o recurso cabível para a defesa dos "
            "interesses do ente público.",
            "Na qualidade de advogado da empresa Alfa S.A., redija a peça processual cabível.",
            "Na qualidade de Procurador do Município de São José, emita parecer jurídico sobre a "
            "consulta formulada pelo Secretário de Saúde.",
        ],
    )
    def test_comando_limpo_fica_igual(self, limpo):
        assert etapa.aparar_comando(limpo) == limpo

    def test_sem_ponto_final_ganha_ponto(self):
        assert etapa.aparar_comando("Na qualidade de Procurador, redija a peça cabível") == (
            "Na qualidade de Procurador, redija a peça cabível."
        )

    def test_abreviacoes_nao_cortam_a_frase(self):
        comando = "Na qualidade de advogado da Beta Ltda. e da Gama S.A., redija a peça cabível."
        # "Ltda." seguido de minúscula não encerra a frase.
        assert etapa.aparar_comando(comando) == comando


class _Resposta:
    def __init__(self, content):
        self.content = content


def _rodar(monkeypatch, tipo_questao, tipo_peca, saida_do_modelo):
    monkeypatch.setattr(etapa, "invocar_com_medicao", lambda *_a, **_k: _Resposta(saida_do_modelo))
    config = get_prompts_for_question(tipo_questao, tipo_peca)
    state = FlowState(disciplina="Direito Civil", tipo_questao=tipo_questao, tipo_peca=tipo_peca)
    state.texto_apoio = "Caso hipotético " * 20
    state.prompts = config
    state.numero_perguntas = config["numero_perguntas"]
    state.numero_quesitos_variaveis = config["numero_quesitos_variaveis"]
    etapa.gerar_perguntas(state, log_results=False)
    return state.perguntas


class TestNaEtapa:
    def test_peca_sai_aparada(self, monkeypatch):
        perguntas = _rodar(
            monkeypatch,
            TipoQuestao.PECA,
            TipoPeca.CONTESTACAO,
            "Na qualidade de advogado da ré, redija a peça processual cabível para a defesa dos "
            "interesses da empresa, abordando as preliminares e o mérito.",
        )
        assert perguntas == [
            "Na qualidade de advogado da ré, redija a peça processual cabível para a defesa dos "
            "interesses da empresa."
        ]

    def test_padrao_nao_e_aparado(self, monkeypatch):
        saida = (
            "1. Considerando o caso, analise a validade do ato, abordando a motivação exigida.\n"
            "2. Discorra sobre a responsabilidade do Estado no caso narrado."
        )
        perguntas = _rodar(monkeypatch, TipoQuestao.PADRAO, None, saida)
        assert len(perguntas) == 2
        assert "abordando a motivação" in perguntas[0]


class TestPrompts:
    @pytest.mark.parametrize("tipo_peca", list(TipoPeca))
    def test_prompt_de_peca_proibe_pistas(self, tipo_peca):
        template = get_prompts_for_question(TipoQuestao.PECA, tipo_peca)["templates"][
            "gerar_perguntas"
        ]
        texto = template.template
        assert "REGRAS DO COMANDO" in texto
        assert "dizer o nome da peça" in texto
        # Os modelos antigos ensinavam a pista ("arguindo as nulidades...").
        modelo = texto.split("**MODELO DE COMANDO:**")[1]
        for pista in (
            "arguindo",
            "abordando",
            "requerendo",
            "efeito suspensivo",
            "admissibilidade",
        ):
            assert pista not in modelo.split("**IMPORTANTE")[0]

    def test_prompt_de_parecer_e_padrao_proibem_roteiro(self):
        parecer = get_prompts_for_question(TipoQuestao.PARECER, None)["templates"][
            "gerar_perguntas"
        ]
        padrao = get_prompts_for_question(TipoQuestao.PADRAO, None)["templates"]["gerar_perguntas"]
        assert "REGRAS DO COMANDO" in parecer.template
        assert "REGRAS DAS PERGUNTAS" in padrao.template
