"""
Validadores adaptados às três modalidades.

O serviço oral tem **uma** forma de questão. Portar seus validadores sem
adaptação reprovaria toda peça e todo parecer — e reprovação errada é o que
ensina a equipe a desligar o gate, momento em que ele deixa de pegar o caso
real. Doc 04 §2: *falso positivo custa mais caro que falso negativo*.

Quatro adaptações, cada uma corrigindo um falso positivo garantido:

1. **severidade por modalidade** — em `parecer` e `peca` a "pergunta" é um
   comando único no vocabulário processual da peça pedida;
2. **rótulos irrelevantes em peça** — o padrão de resposta de uma peça *é*
   feito de artigo e precedente;
3. **separador de milhar** — `art. 1.009` e `art. 1009` são o mesmo artigo;
4. **quesito plano e estrutural** — este repositório usa `QuesitoPergunta`
   plano, e `parecer`/`peca` têm rubricas de forma, não de conteúdo.
"""

from __future__ import annotations

import pytest

from subjective_question_generation.models.schemas import QuesitoPergunta, TipoQuestao
from subjective_question_generation.utils.citation_validator import (
    _normalizar_citacao,
    extrair_citacoes_do_texto,
)
from subjective_question_generation.utils.document_scope_validator import (
    _ROTULOS_IRRELEVANTES_EM_PECA,
    _e_estrutural,
    _iter_quesito_sections,
    _normalize,
    _section_severity,
)

pytestmark = pytest.mark.unit


class TestSeveridadePorModalidade:
    def test_padrao_bloqueia_na_pergunta(self):
        """
        Cobrar do candidato um regime que a fonte não sustenta é exatamente o
        defeito visado: cobrança ampla com fonte estreita.
        """
        assert _section_severity("pergunta_1", TipoQuestao.PADRAO) == "bloqueante"

    @pytest.mark.parametrize("modalidade", [TipoQuestao.PARECER, TipoQuestao.PECA])
    def test_parecer_e_peca_apenas_avisam(self, modalidade):
        """
        Aqui a "pergunta" é um comando único — "interponha o recurso cabível",
        "opine sobre" — redigido no vocabulário processual. Bloquear ali
        reprovaria toda peça e todo parecer.
        """
        assert _section_severity("pergunta_1", modalidade) == "warning"

    @pytest.mark.parametrize("modalidade", list(TipoQuestao))
    def test_texto_apoio_nunca_bloqueia(self, modalidade):
        """
        Ele narra um caso hipotético e precisa de personagens, órgãos, prazos e
        valores que não estão em acórdão nenhum. Inventar o caso **é a tarefa**.
        """
        assert _section_severity("texto_apoio", modalidade) == "warning"

    def test_aceita_string_e_enum(self):
        assert _section_severity("pergunta_1", "peca") == _section_severity(
            "pergunta_1", TipoQuestao.PECA
        )

    def test_sem_modalidade_mantem_o_comportamento_do_oral(self):
        """Compatibilidade: quem não informa a modalidade recebe o padrão."""
        assert _section_severity("pergunta_1") == "bloqueante"


class TestRotulosIrrelevantesEmPeca:
    def test_dispositivo_e_precedente_nao_valem_em_peca(self):
        """
        Endereçamento, cabimento, tempestividade e prequestionamento são feitos
        de artigo e precedente. Cobrar "não cite dispositivo externo" numa peça
        é reprovar a peça por ser uma peça.
        """
        assert "dispositivo normativo externo" in _ROTULOS_IRRELEVANTES_EM_PECA
        assert "precedente ou tribunal específico" in _ROTULOS_IRRELEVANTES_EM_PECA

    def test_a_lista_e_restrita(self):
        """
        Só o que a peça legitimamente exige. Ampliá-la desligaria o validador
        para a modalidade inteira.
        """
        assert len(_ROTULOS_IRRELEVANTES_EM_PECA) == 2


class TestNormalizacaoNumerica:
    def test_separador_de_milhar_some(self):
        """
        `_is_supported` compara por substring literal. Sem isto, uma peça que
        cita corretamente "art. 1.009 do CPC" é reprovada porque o acórdão o
        grafa "art. 1009" — falso positivo bloqueante numa peça sem defeito.
        """
        assert _normalize("art. 1.009") == _normalize("art. 1009")
        assert _normalize("Lei 14.133/2021") == _normalize("Lei 14133/2021")

    def test_decimal_que_nao_e_milhar_fica_intacto(self):
        """`1.9` não é milhar; colapsá-lo mudaria o número."""
        assert "1.9" in _normalize("índice 1.9")

    def test_acento_e_caixa_continuam_normalizados(self):
        assert _normalize("PRESCRIÇÃO") == "prescricao"


class TestQuesitosDesteRepositorio:
    def _quesito(self, nome: str) -> QuesitoPergunta:
        return QuesitoPergunta(
            nome=nome,
            conceito_0="não atende",
            conceito_1="atende parcialmente",
            conceito_2="atende",
            conceito_3="atende bem",
            conceito_4="atende plenamente",
        )

    def test_le_a_forma_plana(self):
        """
        O oral aninha `quesito_variavel` + `criterios`; aqui `QuesitoPergunta`
        é plano. Sem aceitar as duas, o validador varreria zero quesitos e
        passaria em silêncio — pior que reprovar.
        """
        secoes = list(_iter_quesito_sections([self._quesito("Dolo específico na improbidade")]))

        assert len(secoes) == 1
        nome, texto = secoes[0]
        assert nome == "quesito_1"
        assert "Dolo específico" in texto
        assert "atende plenamente" in texto

    def test_le_a_forma_do_oral(self):
        """Compatibilidade com o formato de origem."""
        secoes = list(
            _iter_quesito_sections(
                [{"quesito_variavel": "Tema aninhado", "criterios": {"conceito_0": "ruim"}}]
            )
        )

        assert secoes and "Tema aninhado" in secoes[0][1]

    @pytest.mark.parametrize(
        "nome",
        ["Endereçamento", "Ementa", "Relatório", "Qualificação", "Fechamento", "Paragrafação"],
    )
    def test_quesito_estrutural_e_pulado(self, nome):
        """
        `parecer` e `peca` têm rubricas de FORMA. "Endereçamento" não é regime
        jurídico que precise de lastro em acórdão — passá-lo pelo validador de
        escopo gera puro ruído.
        """
        assert _e_estrutural(nome)
        assert list(_iter_quesito_sections([self._quesito(nome)])) == []

    def test_quesito_tematico_nao_e_pulado(self):
        assert not _e_estrutural("Responsabilidade civil do Estado")
        assert list(_iter_quesito_sections([self._quesito("Responsabilidade civil do Estado")]))

    def test_quesito_sem_nome_nao_explode(self):
        assert list(_iter_quesito_sections([{}])) is not None


class TestNormalizacaoDeCitacao:
    """
    Correção #1 do doc 04 §1: `Informativo nº 1155` foi reprovado como invenção
    porque o documento que o sustenta escreve `Info 1155`. A comparação literal
    reprova citação legítima.
    """

    @pytest.mark.parametrize(
        ("a", "b"),
        [
            ("Informativo nº 1155", "Info 1155"),
            ("Súmula nº 473", "Súmula 473"),
            ("REsp 1.234.567", "REsp 1234567"),
            ("Súmula Vinculante 13", "SV 13"),
            ("Tema 1.069", "Tema 1069"),
        ],
    )
    def test_variantes_normalizam_igual(self, a, b):
        assert _normalizar_citacao(a) == _normalizar_citacao(b)

    def test_forma_abreviada_tambem_e_extraida(self):
        """
        A normalização já tratava `info` como `informativo`, mas o extrator
        exigia a palavra por extenso — a citação abreviada nunca chegava a ser
        conferida. Falso negativo no antialucinação.
        """
        abreviada = extrair_citacoes_do_texto("conforme o Info 1155 do STJ")
        extensa = extrair_citacoes_do_texto("conforme o Informativo nº 1155 do STJ")

        assert abreviada and extensa
        assert abreviada[0].texto_normalizado == extensa[0].texto_normalizado

    def test_decimais_de_tema_sao_preservados(self):
        """Correção #5: extrair `Tema 1.069`, não `Tema 1`."""
        c = extrair_citacoes_do_texto("Tema 1.069 do STF")[0]

        assert "1.069" in c.texto_original
        assert c.texto_normalizado == "tema1069"

    def test_palavra_solta_sem_numero_nao_e_citacao(self):
        assert extrair_citacoes_do_texto("o informativo do tribunal") == []
