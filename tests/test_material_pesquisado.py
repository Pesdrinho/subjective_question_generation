"""
Injeção do material pesquisado — a entrega que decide o projeto.

Clientes de fonte, contrato de evidência, congelamento e auditoria só produzem
efeito se o material entrar no pedido feito ao modelo. Todas as fontes
confiáveis entram no mesmo nível, sem item principal.

Injeção e anti-spoiler são **uma entrega só**. No serviço oral, assim que o
acórdão chegou ao gerador o enunciado passou a citar tribunal, tese e
"repercussão geral" — três execuções seguidas vazaram a resposta. Injetar sem
proteger o enunciado troca um defeito por outro.
"""

from __future__ import annotations

import pytest

from subjective_question_generation.models.schemas import (
    FlowState,
    TipoPeca,
    TipoQuestao,
)
from subjective_question_generation.question_config.blocos_evidencia import (
    bloco_evidencia,
    bloco_para_prompt,
)
from subjective_question_generation.question_config.prompt_selector import prompt_selector
from subjective_question_generation.utils.prompt_templates import (
    formatar_prompt_com_validacao,
)

pytestmark = pytest.mark.unit

MATERIAL = (
    "MATERIAL PESQUISADO — 2 fonte(s) confiável(is), todas no mesmo nível.\n"
    "[FONTE 1] JULGADO · id STJ:1\n"
    "REsp 1.234.567/SP | STJ\n"
    "A configuração do ato de improbidade exige dolo específico.\n\n"
    "[FONTE 2] NORMA (texto vigente) · id PLANALTO:LEI:8429:1992:art-11\n"
    "Lei 8.429/1992 — art. 11\n"
    "Constitui ato de improbidade a ação dolosa que atenta contra os princípios."
)
LEGISLACAO = "LEGISLAÇÃO — Lei 8.429/1992\nVIGÊNCIA ✅ art. 11: VIGENTE"

CONFIGURACOES = [(TipoQuestao.PADRAO, None), (TipoQuestao.PARECER, None)] + [
    (TipoQuestao.PECA, p) for p in TipoPeca
]

VARIAVEIS = {
    "gerar_texto_apoio": {"disciplina": "D", "contexto_pesquisa": "C"},
    "gerar_perguntas": {
        "disciplina": "D", "texto_apoio": "T", "numero_perguntas": 2, "contexto_pesquisa": "C",
    },
    "gerar_padrao_resposta": {
        "disciplina": "D", "perguntas": "P", "texto_apoio": "T", "contexto_pesquisa": "C",
    },
}


def _estado(tipo_questao=TipoQuestao.PADRAO, tipo_peca=None, **over) -> FlowState:
    s = FlowState(disciplina="Direito Administrativo", tipo_questao=tipo_questao, tipo_peca=tipo_peca)
    s.material_pesquisado = over.get("material_pesquisado", MATERIAL)
    s.contexto_legislacao = over.get("contexto_legislacao", LEGISLACAO)
    return s


class TestTodosOsTemplatesRecebemABloco:
    """
    São 24 templates vivos: 3 constantes × 8 arquivos. O
    `PROMPT_QUESITOS_VARIAVEIS` é código morto — o prompt vivo de quesitos está
    em `flow/etapas/gerar_quesitos.py`.
    """

    @pytest.mark.parametrize(("tipo_questao", "tipo_peca"), CONFIGURACOES)
    @pytest.mark.parametrize("etapa", list(VARIAVEIS))
    def test_template_declara_e_consome_a_variavel(self, tipo_questao, tipo_peca, etapa):
        """
        `formatar_prompt_com_validacao` LEVANTA em variável declarada e
        ausente, e um `{placeholder}` no corpo que não é declarado nem passado
        vira `KeyError` na formatação. Declaração e corpo têm que andar juntos.
        """
        template = prompt_selector.obter_prompts_completos(tipo_questao, tipo_peca)["templates"][etapa]

        assert "bloco_evidencia" in template.input_variables

        saida = formatar_prompt_com_validacao(
            template, {**VARIAVEIS[etapa], "bloco_evidencia": "MARCADOR-UNICO"}, etapa
        )

        assert "MARCADOR-UNICO" in saida
        assert "{bloco_evidencia}" not in saida

    @pytest.mark.parametrize(("tipo_questao", "tipo_peca"), CONFIGURACOES)
    @pytest.mark.parametrize("etapa", list(VARIAVEIS))
    def test_falta_da_variavel_falha_alto(self, tipo_questao, tipo_peca, etapa):
        """
        Se alguém remover a variável de um sítio de montagem, o erro tem que
        aparecer na formatação — não virar um prompt sem material, em silêncio.
        """
        template = prompt_selector.obter_prompts_completos(tipo_questao, tipo_peca)["templates"][etapa]

        with pytest.raises(ValueError, match="bloco_evidencia"):
            formatar_prompt_com_validacao(template, VARIAVEIS[etapa], etapa)


class TestMaterialChegaComoBaseDeConhecimento:
    def test_enunciado_apresenta_o_material_como_base_da_questao(self):
        """O tema vem do material, que tem todas as fontes no mesmo nível."""
        bloco = bloco_evidencia("texto_apoio", "padrao", material_pesquisado=MATERIAL)

        assert "BASE DE CONHECIMENTO DA QUESTÃO" in bloco
        assert "mesmo peso" in bloco
        assert "UMA CONTROVÉRSIA JURÍDICA" in bloco
        assert "não para escolher outro assunto" in bloco

    def test_todas_as_fontes_estao_no_bloco(self):
        bloco = bloco_evidencia("texto_apoio", "padrao", material_pesquisado=MATERIAL)

        assert "dolo específico" in bloco
        assert "atenta contra os princípios" in bloco

    def test_nenhum_rotulo_de_ancora_ou_prioridade(self):
        for etapa in ("texto_apoio", "perguntas", "padrao_resposta"):
            bloco = bloco_evidencia(etapa, "padrao", material_pesquisado=MATERIAL).lower()
            for proibido in ("âncora", "ancora", "hierarquia", "prioridade máxima"):
                assert proibido not in bloco, (etapa, proibido)

    def test_prompts_nao_trazem_hierarquia_de_fontes(self):
        """A ordem "contexto, depois memória" e a tag [ÁREA] inexistente saíram."""
        for tipo_questao, tipo_peca in CONFIGURACOES:
            templates = prompt_selector.obter_prompts_completos(tipo_questao, tipo_peca)["templates"]
            for etapa in VARIAVEIS:
                texto = templates[etapa].template
                assert "HIERARQUIA DE FONTES" not in texto, (tipo_questao, tipo_peca, etapa)
                assert "[ÁREA]" not in texto, (tipo_questao, tipo_peca, etapa)

    def test_material_chega_ao_prompt_final(self):
        """A prova de ponta a ponta: o texto das fontes está no prompt montado."""
        estado = _estado()
        template = prompt_selector.obter_prompts_completos(TipoQuestao.PADRAO, None)["templates"][
            "gerar_texto_apoio"
        ]

        prompt = formatar_prompt_com_validacao(
            template,
            {**VARIAVEIS["gerar_texto_apoio"], "bloco_evidencia": bloco_para_prompt("texto_apoio", estado)},
            "gerar_texto_apoio",
        )

        assert "dolo específico" in prompt
        assert "BASE DE CONHECIMENTO DA QUESTÃO" in prompt


class TestAntiSpoiler:
    """
    Sem este bloco, três execuções seguidas do serviço oral vazaram tribunal,
    tese e "repercussão geral" para o enunciado. Com ele, as duas seguintes
    saíram limpas.
    """

    @pytest.mark.parametrize("modalidade", ["padrao", "parecer", "peca"])
    def test_enunciado_e_comando_recebem_anti_spoiler(self, modalidade):
        for etapa in ("texto_apoio", "perguntas"):
            bloco = bloco_evidencia(etapa, modalidade, material_pesquisado=MATERIAL)
            assert "NÃO PODE ATRAVESSAR" in bloco, f"{etapa}/{modalidade}"

    def test_proibe_o_que_entrega_a_resposta(self):
        bloco = bloco_evidencia("texto_apoio", "padrao", material_pesquisado=MATERIAL)

        for proibido in ("repercussão geral", "leading case", "tese firmada",
                         "número do processo", "relator", "conforme decidido"):
            assert proibido in bloco, proibido

    def test_padrao_de_resposta_NAO_recebe_anti_spoiler(self):
        """
        Aqui a tese é o que se quer: é o espelho de correção, não o enunciado.
        Um bloco único ou vazaria a tese no enunciado, ou a proibiria na
        resposta.
        """
        bloco = bloco_evidencia("padrao_resposta", "padrao", material_pesquisado=MATERIAL)

        assert "NÃO PODE ATRAVESSAR" not in bloco
        assert "DEVEM aparecer" in bloco

    def test_peca_pode_declarar_a_postura_processual(self):
        """
        Uma apelação sem sentença e sem data de intimação é irrespondível. O
        anti-spoiler não pode proibir o que a peça exige.
        """
        bloco = bloco_evidencia("texto_apoio", "peca", material_pesquisado=MATERIAL)

        assert "O QUE A PEÇA EXIGE" in bloco
        assert "data de intimação" in bloco
        assert "qual recurso cabe" in bloco  # a solução continua proibida

    def test_parecer_pode_declarar_a_consulta(self):
        """Um parecer sem a consulta não tem objeto."""
        bloco = bloco_evidencia("texto_apoio", "parecer", material_pesquisado=MATERIAL)

        assert "O QUE O PARECER EXIGE" in bloco
        assert "quem consulta" in bloco

    def test_padrao_nao_recebe_excecao_de_modalidade(self):
        bloco = bloco_evidencia("texto_apoio", "padrao", material_pesquisado=MATERIAL)

        assert "O QUE A PEÇA EXIGE" not in bloco
        assert "O QUE O PARECER EXIGE" not in bloco


class TestRegrasDeCitacao:
    def test_padrao_de_resposta_traz_as_regras(self):
        bloco = bloco_evidencia(
            "padrao_resposta", "padrao", material_pesquisado=MATERIAL, contexto_legislacao=LEGISLACAO
        )

        assert "REGRAS DE CITAÇÃO" in bloco
        assert "REVOGADO não pode servir de fundamento" in bloco
        assert "NÃO LOCALIZADA não existe" in bloco

    def test_legislacao_verificada_entra_no_bloco_da_resposta(self):
        bloco = bloco_evidencia(
            "padrao_resposta", "padrao", material_pesquisado=MATERIAL, contexto_legislacao=LEGISLACAO
        )

        assert "LEGISLAÇÃO VERIFICADA" in bloco
        assert "art. 11: VIGENTE" in bloco

    def test_enunciado_nao_recebe_legislacao(self):
        """O texto de apoio narra o caso; dispositivo ali é spoiler."""
        bloco = bloco_evidencia(
            "texto_apoio", "padrao", material_pesquisado=MATERIAL, contexto_legislacao=LEGISLACAO
        )

        assert "LEGISLAÇÃO VERIFICADA" not in bloco


class TestSemMaterial:
    """
    Vazio é lido pelo modelo como licença para completar de memória — a origem
    da citação inventada.
    """

    @pytest.mark.parametrize("etapa", ["texto_apoio", "perguntas", "padrao_resposta"])
    def test_ausencia_de_material_vira_instrucao(self, etapa):
        bloco = bloco_evidencia(etapa, "padrao")

        assert bloco.strip()
        assert "NÃO invente" in bloco or "NÃO inventar" in bloco or "sem inventar" in bloco

    def test_enunciado_sem_material_proibe_citar(self):
        bloco = bloco_evidencia("texto_apoio", "padrao")

        assert "NÃO cite" in bloco

    def test_estado_sem_material_ainda_produz_bloco(self):
        estado = _estado(material_pesquisado="", contexto_legislacao="")

        assert bloco_para_prompt("texto_apoio", estado).strip()


class TestGuardrailReescrito:
    def test_nao_manda_mais_ignorar_a_base(self):
        """
        A versão anterior pedia "NÃO se limite à base de conhecimento —
        utilize seu conhecimento jurídico para citar os artigos relevantes".
        Isso resolvia o sintoma criando a doença: conhecimento pré-treinado
        sobre número de processo é invenção.
        """
        import importlib
        import inspect

        # `from ...etapas import gerar_resposta` devolveria a FUNÇÃO: o
        # `etapas/__init__.py` reexporta o nome e sombreia o submódulo.
        modulo = importlib.import_module(
            "subjective_question_generation.flow.etapas.gerar_resposta"
        )
        fonte = inspect.getsource(modulo.gerar_resposta)

        # A frase ainda aparece no COMENTÁRIO que explica por que foi
        # removida. O que não pode existir é a instrução — dentro da string do
        # prompt de reforço.
        inicio = fonte.index("prompt_reforco = prompt_resposta")
        instrucao = fonte[inicio : fonte.index('"""', fonte.index('"""', inicio) + 3)]

        assert "NÃO se limite à base" not in instrucao
        assert "utilize seu conhecimento jurídico" not in instrucao
        assert "TEM material suficiente no contexto" in instrucao

    def test_aceite_do_retry_nao_e_por_comprimento(self):
        """
        A versão anterior aceitava a nova resposta quando ela crescia 20%, e
        podia escolher uma resposta mais longa e igualmente evasiva.
        Comprimento não é lastro.
        """
        import importlib
        import inspect

        # `from ...etapas import gerar_resposta` devolveria a FUNÇÃO: o
        # `etapas/__init__.py` reexporta o nome e sombreia o submódulo.
        modulo = importlib.import_module(
            "subjective_question_generation.flow.etapas.gerar_resposta"
        )
        fonte = inspect.getsource(modulo.gerar_resposta)

        assert "* 1.2" not in fonte
        assert "deixou de ser evasiva" in fonte
