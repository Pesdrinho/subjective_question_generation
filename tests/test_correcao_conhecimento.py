"""
Conhecimento da modalidade extraído dos prompts de geração (`grading/conhecimento.py`).

O texto é extraído por marcadores dos `question_config/**/prompts.py`. Se
alguém renomear um marcador num prompt de geração, a correção perde a seção em
silêncio — estes testes são o alarme. Eles também garantem que nenhum
placeholder do template de origem (`{disciplina}`) sobrevive no texto que vai
para o prompt do corretor.
"""

from __future__ import annotations

import string

import pytest

from subjective_question_generation.grading import conhecimento as C
from subjective_question_generation.grading.conhecimento import (
    ConhecimentoModalidade,
    conhecimento_modalidade,
    placeholders_nao_resolvidos,
)
from subjective_question_generation.models.schemas import TipoPeca, TipoQuestao
from subjective_question_generation.question_config.blocos_evidencia import _REGRAS_DE_CITACAO

pytestmark = pytest.mark.unit

PECAS = [p.value for p in TipoPeca]
MODALIDADES = [("padrao", None), ("parecer", None)] + [("peca", p) for p in PECAS]


def _ids(par: tuple[str, str | None]) -> str:
    return par[1] or par[0]


@pytest.fixture(params=MODALIDADES, ids=_ids)
def conhecimento(request) -> ConhecimentoModalidade:
    return conhecimento_modalidade(*request.param)


# --------------------------------------------------------------------------- #
#                        Seções presentes onde devem existir                   #
# --------------------------------------------------------------------------- #


class TestSecoesPorModalidade:
    def test_diretrizes_nao_vazias_e_sem_regua(self, conhecimento):
        texto = conhecimento.diretrizes_espelho
        assert texto
        assert "═" not in texto
        assert "ADERÊNCIA TOTAL AO ENUNCIADO" in texto
        assert "CORREÇÃO JURÍDICA" in texto
        assert "ESTILO PGE/AGU" in texto
        assert "VALIDAÇÃO DE DISPOSITIVOS LEGAIS" in texto

    def test_diretrizes_param_antes_do_lembrete_e_do_formato(self, conhecimento):
        texto = conhecimento.diretrizes_espelho
        assert "DIRETRIZES OBRIGATÓRIAS" not in texto  # o marcador é cabeçalho, não conteúdo
        assert "LEMBRETE FINAL" not in texto
        # Instrução de renderização do LLM gerador (sem markdown/bullets) não
        # pode virar critério de desconto do candidato.
        assert "FORMATO DO TEXTO" not in texto
        assert "bullet" not in texto.casefold()

    def test_diretrizes_nao_trazem_o_guardrail_do_gerador(self, conhecimento):
        # O guardrail anti-resposta-evasiva fica ANTES das diretrizes.
        assert "GUARDRAIL CRÍTICO" not in conhecimento.diretrizes_espelho
        assert "HIERARQUIA DE FONTES" not in conhecimento.diretrizes_espelho

    @pytest.mark.parametrize(("tipo", "peca"), MODALIDADES, ids=[_ids(m) for m in MODALIDADES])
    def test_foco_de_avaliacao(self, tipo, peca):
        foco = conhecimento_modalidade(tipo, peca).foco_avaliacao
        assert foco
        if peca == "peticao_inicial":
            # Sem "FOCO": o equivalente é a lista de quesitos obrigatórios.
            assert "FOCO DE AVALIAÇÃO" not in foco
            assert "QUESITOS OBRIGATÓRIOS" in foco
            assert "Análise de Tutela de Urgência" in foco
        else:
            assert foco.startswith("FOCO DE AVALIAÇÃO")
        # Nunca arrasta o formato JSON pedido ao gerador de quesitos.
        assert "FORMATO DE RESPOSTA" not in foco
        assert "quesitos_especificos" not in foco
        assert "**" not in foco

    @pytest.mark.parametrize("peca", ["contestacao", "apelacao", "agravo_instrumento"])
    def test_observacao_geral_incluida(self, peca):
        assert "OBSERVAÇÃO GERAL" in conhecimento_modalidade("peca", peca).foco_avaliacao

    def test_observacao_da_apelacao_traz_efeito_suspensivo(self):
        foco = conhecimento_modalidade("peca", "apelacao").foco_avaliacao
        assert "art. 1.012" in foco

    @pytest.mark.parametrize("peca", PECAS)
    def test_instrucao_de_gabarito_nas_pecas(self, peca):
        assert "INSTRUÇÃO DE GABARITO" in conhecimento_modalidade("peca", peca).foco_avaliacao

    @pytest.mark.parametrize("peca", PECAS)
    def test_coerencia_temporal_so_nas_pecas(self, peca):
        texto = conhecimento_modalidade("peca", peca).coerencia_temporal
        assert texto.startswith("MECANISMO DE COERÊNCIA TEMPORAL")
        assert "Prazo Prescricional" in texto
        assert "DD/MM/AAAA" in texto
        # Termina no bloco de passos: a prosa seguinte do prompt não entra.
        assert "narrativa contínua" not in texto
        assert "FOCO PARA PETIÇÕES" not in texto
        assert "INSTRUÇÕES ESPECÍFICAS" not in texto

    @pytest.mark.parametrize("tipo", ["padrao", "parecer"])
    def test_sem_coerencia_temporal_fora_da_peca(self, tipo):
        assert conhecimento_modalidade(tipo).coerencia_temporal == ""

    def test_regras_de_citacao_reaproveitadas_com_enquadramento(self, conhecimento):
        texto = conhecimento.regras_citacao
        assert _REGRAS_DE_CITACAO in texto  # o texto original, sem reescrita
        assert texto.index("Na correção") < texto.index(_REGRAS_DE_CITACAO)
        assert "revogado" in texto.casefold()

    @pytest.mark.parametrize(
        ("tipo", "peca", "rotulo"),
        [
            ("padrao", None, "Questão discursiva"),
            ("parecer", None, "Parecer jurídico"),
            ("peca", "peticao_inicial", "Petição inicial"),
            ("peca", "contestacao", "Contestação"),
            ("peca", "apelacao", "Apelação"),
            ("peca", "agravo_instrumento", "Agravo de instrumento"),
            ("peca", "recurso_especial", "Recurso especial"),
            ("peca", "recurso_extraordinario", "Recurso extraordinário"),
        ],
    )
    def test_rotulo(self, tipo, peca, rotulo):
        c = conhecimento_modalidade(tipo, peca)
        assert c.rotulo == rotulo
        assert (c.tipo_questao, c.tipo_peca) == (tipo, peca)


# --------------------------------------------------------------------------- #
#                                   Checklist                                  #
# --------------------------------------------------------------------------- #


class TestChecklistEstrutural:
    def test_nao_vazio_e_sem_marcadores(self, conhecimento):
        itens = conhecimento.checklist_estrutural
        assert isinstance(itens, tuple)
        assert len(itens) >= 5
        for item in itens:
            assert item and item == item.strip()
            assert not item.startswith(("-", "•", "a)", "b)"))
            assert not item.endswith(":")

    def test_apelacao_tem_interposicao_e_razoes(self):
        itens = conhecimento_modalidade("peca", "apelacao").checklist_estrutural
        interposicao = [i for i in itens if i.startswith("Petição de Interposição — ")]
        razoes = [i for i in itens if i.startswith("Razões Recursais — ")]
        assert len(interposicao) == 5
        assert len(razoes) == 7
        assert any("Endereçamento ao juízo a quo" in i for i in interposicao)
        assert any("retratação" in i for i in interposicao)
        assert any("Admissibilidade" in i and "art. 183" in i for i in razoes)
        assert any("Efeito suspensivo" in i for i in razoes)
        assert any("Pedidos" in i for i in razoes)

    @pytest.mark.parametrize(
        ("peca", "esperado"),
        [
            ("agravo_instrumento", "peças obrigatórias (art. 1.017)"),
            ("recurso_especial", "relevância (EC 125/2022)"),
            ("recurso_extraordinario", "Repercussão geral"),
        ],
    )
    def test_recursos_tem_duas_partes_e_item_proprio(self, peca, esperado):
        itens = conhecimento_modalidade("peca", peca).checklist_estrutural
        assert any(i.startswith("Petição de Interposição — ") for i in itens)
        assert any(i.startswith("Razões Recursais — ") for i in itens)
        assert any(esperado in i for i in itens)

    @pytest.mark.parametrize(
        ("peca", "esperado"),
        [
            ("peticao_inicial", ["Endereçamento ao juízo competente", "Valor da causa", "Provas"]),
            ("contestacao", ["Tempestividade (prazo em dobro art. 183 CPC)", "Fechamento"]),
        ],
    )
    def test_pecas_de_primeiro_grau_sem_partes(self, peca, esperado):
        itens = conhecimento_modalidade("peca", peca).checklist_estrutural
        assert not any("—" in i for i in itens)
        for e in esperado:
            assert e in itens

    def test_parecer_tem_os_blocos_do_parecer(self):
        itens = conhecimento_modalidade("parecer").checklist_estrutural
        cabecas = [i.split(":")[0] for i in itens]
        assert cabecas == [
            "Cabeçalho",
            "Ementa",
            "Relatório",
            "Fundamentação Jurídica",
            "Conclusão",
            "Fechamento",
        ]

    def test_padrao_subitens_herdam_o_pai_e_delimitador_sai(self):
        itens = conhecimento_modalidade("padrao").checklist_estrutural
        assert (
            "Cada resposta deve conter — Fundamentação Legal: dispositivos e princípios aplicáveis"
            in itens
        )
        assert not any(i == "Cada resposta deve conter" for i in itens)
        # Convenção de saída do LLM gerador, não exigência ao candidato.
        assert not any("delimitador" in i.casefold() for i in itens)


# --------------------------------------------------------------------------- #
#                        Placeholders e segurança de format                    #
# --------------------------------------------------------------------------- #


class TestPlaceholders:
    def test_nenhum_placeholder_em_nenhum_campo(self, conhecimento):
        campos = [
            conhecimento.diretrizes_espelho,
            conhecimento.foco_avaliacao,
            conhecimento.coerencia_temporal,
            conhecimento.regras_citacao,
            conhecimento.rotulo,
            *conhecimento.checklist_estrutural,
            conhecimento.como_texto(),
        ]
        for campo in campos:
            assert placeholders_nao_resolvidos(campo) == []
            assert "{" not in campo and "}" not in campo

    def test_texto_seguro_como_valor_de_format(self, conhecimento):
        texto = conhecimento.como_texto()
        assert "<<{conhecimento}>>".format(conhecimento=texto) == f"<<{texto}>>"

    def test_renderizar_neutro_resolve_disciplina_e_chaves_escapadas(self):
        saida = C._renderizar_neutro('Direito {disciplina}: {{"a": 1}} e {outro}')
        assert saida == 'Direito [disciplina da questão]: {"a": 1} e [outro]'

    def test_renderizar_neutro_tolera_template_invalido(self):
        assert C._renderizar_neutro("chave { solta") == "chave { solta"

    def test_detector_de_placeholder(self):
        assert placeholders_nao_resolvidos("a {disciplina} b {x_1}") == ["{disciplina}", "{x_1}"]
        assert placeholders_nao_resolvidos("sem nada {} aqui") == []


# --------------------------------------------------------------------------- #
#                                  como_texto                                  #
# --------------------------------------------------------------------------- #


class TestComoTexto:
    def test_ordem_das_secoes(self):
        texto = conhecimento_modalidade("peca", "apelacao").como_texto(max_chars=50_000)
        cabecalhos = [
            "[DIRETRIZES DO ESPELHO]",
            "[O QUE AVALIAR NESTA MODALIDADE]",
            "[REGRAS DE CITAÇÃO]",
            "[COERÊNCIA TEMPORAL (prazos e prescrição)]",
        ]
        posicoes = [texto.index(c) for c in cabecalhos]
        assert posicoes == sorted(posicoes)

    def test_secao_vazia_nao_gera_cabecalho(self):
        texto = conhecimento_modalidade("padrao").como_texto(max_chars=50_000)
        assert "[COERÊNCIA TEMPORAL" not in texto

    def test_cabe_no_limite_padrao_em_todas_as_modalidades(self, conhecimento):
        texto = conhecimento.como_texto()
        assert len(texto) <= 6000
        assert "truncado" not in texto  # hoje nenhuma modalidade precisa de corte

    def test_trunca_com_aviso(self):
        c = conhecimento_modalidade("peca", "recurso_especial")
        completo = c.como_texto(max_chars=50_000)
        cortado = c.como_texto(max_chars=1500)
        assert len(cortado) <= 1500
        assert cortado.endswith("truncado em 1500 caracteres ...]")
        assert completo.startswith(cortado.split("\n\n[...")[0])

    def test_limite_minusculo_nao_quebra(self):
        assert len(conhecimento_modalidade("parecer").como_texto(max_chars=10)) == 10


# --------------------------------------------------------------------------- #
#                           Entrada, cache e armadilhas                        #
# --------------------------------------------------------------------------- #


class TestEntrada:
    def test_peca_sem_tipo_peca_e_erro(self):
        # O prompt_selector cairia em peticao_inicial em silêncio.
        with pytest.raises(ValueError, match="tipo_peca"):
            conhecimento_modalidade("peca", None)
        with pytest.raises(ValueError, match="tipo_peca"):
            conhecimento_modalidade(TipoQuestao.PECA, "")

    def test_tipo_invalido_e_erro(self):
        with pytest.raises(ValueError):
            conhecimento_modalidade("prova_oral", None)
        with pytest.raises(ValueError):
            conhecimento_modalidade("peca", "mandado_de_seguranca")

    def test_enum_e_string_sao_equivalentes_e_cacheados(self):
        a = conhecimento_modalidade(TipoQuestao.PECA, TipoPeca.APELACAO)
        b = conhecimento_modalidade("peca", "apelacao")
        assert a is b

    def test_tipo_peca_ignorado_fora_da_peca(self):
        # Há questões reais de parecer gravadas com tipo_peca preenchido.
        assert conhecimento_modalidade("parecer", "agravo_instrumento") is conhecimento_modalidade(
            "parecer"
        )

    def test_imutavel(self, conhecimento):
        with pytest.raises(AttributeError):
            conhecimento.rotulo = "outro"  # type: ignore[misc]


class TestMarcadoresDosPrompts:
    """Se um destes falhar, alguém mudou um prompt de geração e a extração quebrou."""

    @pytest.mark.parametrize(("tipo", "peca"), MODALIDADES, ids=[_ids(m) for m in MODALIDADES])
    def test_marcadores_existem_nos_templates(self, tipo, peca):
        from subjective_question_generation.question_config.prompt_selector import (
            prompt_selector,
        )

        templates = prompt_selector.obter_prompts_completos(
            TipoQuestao(tipo), TipoPeca(peca) if peca else None
        )["templates"]
        resposta = templates["gerar_padrao_resposta"].template
        assert C.MARCADOR_DIRETRIZES in resposta
        assert "LEMBRETE FINAL" in resposta
        assert any(m in resposta for m in C.MARCADORES_FIM_DIRETRIZES)
        if tipo == "peca":
            assert C.MARCADOR_COERENCIA in templates["gerar_texto_apoio"].template

    def test_templates_sao_format_strings_validas(self):
        """`_renderizar_neutro` depende de o template ser parseável por str.format."""
        from subjective_question_generation.question_config.prompt_selector import (
            prompt_selector,
        )

        for tipo, peca in MODALIDADES:
            templates = prompt_selector.obter_prompts_completos(
                TipoQuestao(tipo), TipoPeca(peca) if peca else None
            )["templates"]
            for t in templates.values():
                list(string.Formatter().parse(t.template))
