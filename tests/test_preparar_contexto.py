"""
Congelamento do contexto de geração.

O contrato é `prepare → readiness → freeze → generate → validate`: toda I/O
termina aqui, e os nós geradores só consomem o snapshot.

Três coisas que estes testes travam, e que são específicas das subjetivas:

1. **o piso de lastro varia por modalidade** — o padrão de resposta de uma peça
   é muito mais longo que o de uma dissertativa, e o mesmo bundle que sustenta
   uma é fino demais para a outra;
2. **a consulta de busca varia por subtipo de peça** — o que ancora uma peça é
   o cabimento e o rito, não o mérito;
3. **o bundle não viaja no estado** — ele é persistido uma vez, e o estado
   carrega só a identificação verificável.
"""

from __future__ import annotations

import pytest

from subjective_question_generation.flow.etapas.preparar_contexto import (
    TERMOS_POR_PECA,
    montar_consulta_de_pesquisa,
    preparar_contexto_geracao,
)
from subjective_question_generation.models.evidence import EvidenceBundle, EvidenceItem
from subjective_question_generation.models.schemas import FlowState, TipoPeca, TipoQuestao
from subjective_question_generation.research.evidence_builder import (
    LASTRO_MINIMO_POR_MODALIDADE,
    bundle_tem_lastro_suficiente,
    lastro_minimo,
)
from subjective_question_generation.research.source_verifier import (
    MINIMO_PALAVRAS_CONTEUDO,
)

pytestmark = pytest.mark.unit


def _estado(**over) -> FlowState:
    dados = {"disciplina": "Direito Civil", "tipo_questao": TipoQuestao.PADRAO}
    dados.update(over)
    return FlowState(**dados)


def _bundle(palavras: int) -> EvidenceBundle:
    item = EvidenceItem(
        evidence_id="STJ:1",
        source_type="judgment",
        authority_level="official_primary",
        verification_status="content_verified",
        official_url="https://stj.jus.br/x",
        title="REsp 1.234.567/SP",
        full_text=" ".join(["palavra"] * palavras),
    )
    return EvidenceBundle(
        bundle_id="b1", discipline="Direito Civil", anchor_evidence_id="STJ:1", items=[item]
    )


class TestLastroPorModalidade:
    def test_pisos_crescem_com_o_tamanho_da_resposta(self):
        assert (
            LASTRO_MINIMO_POR_MODALIDADE["padrao"]
            < LASTRO_MINIMO_POR_MODALIDADE["parecer"]
            < LASTRO_MINIMO_POR_MODALIDADE["peca"]
        )

    @pytest.mark.parametrize(
        ("modalidade", "esperado"), [("padrao", 400), ("parecer", 600), ("peca", 800)]
    )
    def test_piso_da_modalidade(self, modalidade, esperado):
        assert lastro_minimo(modalidade) == esperado

    def test_aceita_enum_e_string(self):
        assert lastro_minimo(TipoQuestao.PECA) == lastro_minimo("peca")

    def test_modalidade_desconhecida_cai_no_piso_mais_baixo(self):
        """Melhor exigir de menos que barrar uma modalidade nova em silêncio."""
        assert lastro_minimo("inexistente") == lastro_minimo("padrao")
        assert lastro_minimo(None) == lastro_minimo("padrao")

    def test_mesmo_bundle_passa_em_padrao_e_reprova_em_peca(self):
        """
        A razão de existir do piso por modalidade: 500 palavras sustentam uma
        dissertativa e não sustentam uma peça processual.
        """
        b = _bundle(500)

        ok_padrao, _ = bundle_tem_lastro_suficiente(b, minimo=lastro_minimo("padrao"))
        ok_peca, motivo = bundle_tem_lastro_suficiente(b, minimo=lastro_minimo("peca"))

        assert ok_padrao is True
        assert ok_peca is False
        assert "800" in motivo

    def test_nao_contamina_a_constante_de_verificacao_de_item(self):
        """
        ⚠️ `MINIMO_PALAVRAS_CONTEUDO` governa OUTRA decisão — se um ITEM tem
        texto bastante para valer como fundamento. Subi-la para 800 rebaixaria
        todo item legítimo e contradiria a escada de verificação do doc 07 §6.
        São dois juízos distintos que por acaso se medem na mesma unidade.
        """
        assert MINIMO_PALAVRAS_CONTEUDO == 100
        assert MINIMO_PALAVRAS_CONTEUDO < min(LASTRO_MINIMO_POR_MODALIDADE.values())

    def test_bundle_magro_nao_e_erro(self):
        """A geração segue; quem consome é que precisa saber."""
        ok, motivo = bundle_tem_lastro_suficiente(_bundle(50), minimo=400)

        assert ok is False
        assert "conhecimento pré-treinado" in motivo


class TestConsultaPorModalidade:
    def test_padrao_usa_disciplina_e_tema(self):
        s = _estado(disciplina="Direito Penal")
        s.consulta_jurisprudencia = "dosimetria da pena"

        assert montar_consulta_de_pesquisa(s) == "Direito Penal dosimetria da pena"

    @pytest.mark.parametrize("subtipo", list(TipoPeca))
    def test_toda_peca_acrescenta_vocabulario_processual(self, subtipo):
        """
        O que ancora uma peça é o cabimento e o rito, não o mérito. Buscar pelo
        mérito traz acórdão que não sustenta a peça pedida.
        """
        s = _estado(tipo_questao=TipoQuestao.PECA, tipo_peca=subtipo)
        s.consulta_jurisprudencia = "tema qualquer"

        consulta = montar_consulta_de_pesquisa(s)

        assert TERMOS_POR_PECA[subtipo.value] in consulta

    def test_todo_subtipo_tem_vocabulario(self):
        assert {t.value for t in TipoPeca} == set(TERMOS_POR_PECA)

    def test_parecer_nao_recebe_vocabulario_processual(self):
        """Para parecer o recorte é material, não processual."""
        s = _estado(tipo_questao=TipoQuestao.PARECER)
        s.consulta_jurisprudencia = "responsabilidade do gestor"

        consulta = montar_consulta_de_pesquisa(s)

        assert not any(v in consulta for v in TERMOS_POR_PECA.values())

    def test_sem_consulta_formulada_usa_so_a_disciplina(self):
        assert montar_consulta_de_pesquisa(_estado()) == "Direito Civil"


class TestInterruptorDeRollback:
    async def test_desligado_nao_pesquisa_e_avisa_o_modelo(self, monkeypatch):
        """
        Com o pipeline desligado a âncora vira instrução de escopo, **não**
        string vazia: vazio é lido como licença para completar de memória.
        """
        monkeypatch.setenv("USE_EVIDENCE_PIPELINE", "false")
        s = _estado()

        await preparar_contexto_geracao(s, log_results=False)

        assert s.resumo_evidencia is None
        assert s.material_ancora
        assert "NÃO cite" in s.material_ancora


class TestDegradacao:
    async def test_falha_de_pesquisa_nao_derruba_a_geracao(self, monkeypatch):
        """
        Falha de pesquisa degrada a qualidade; ela não pode custar uma geração.
        Mas também não pode virar silêncio.
        """
        import subjective_question_generation.flow.etapas.preparar_contexto as modulo

        class _OrquestradorQuebrado:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *_exc):
                return False

            async def montar_bundle(self, *_a, **_k):
                raise RuntimeError("todas as fontes fora do ar")

        monkeypatch.setattr(modulo, "ResearchOrchestrator", _OrquestradorQuebrado)

        s = _estado()
        await preparar_contexto_geracao(s, log_results=False)  # não deve levantar

        assert "pesquisa_oficial" in s.fontes_com_falha
        assert "todas as fontes fora do ar" in s.fontes_com_falha["pesquisa_oficial"]
        assert s.material_ancora, "âncora não pode ficar vazia"
        assert "NÃO invente" in s.material_ancora


class TestPlumbingDoGrafo:
    def test_no_esta_registrado_nos_requisitos(self):
        from subjective_question_generation.utils.state_helpers import get_step_requirements

        assert "preparar_contexto_geracao" in get_step_requirements()

    @pytest.mark.parametrize(
        "campo",
        [
            "material_ancora",
            "generation_context_id",
            "generation_context_hash",
            "context_ready",
            "resumo_evidencia",
            "consulta_jurisprudencia",
        ],
    )
    def test_campos_declarados_no_flowstate(self, campo):
        """Chave não declarada é descartada em silêncio pelo LangGraph."""
        assert campo in FlowState.model_fields

    def test_congelamento_vem_antes_da_geracao(self):
        """
        Se rodasse depois, o material serviria no máximo para conferir o que o
        modelo já tinha inventado.
        """
        from subjective_question_generation.flow.questao_flow import get_questao_graph

        arestas = {(e.source, e.target) for e in get_questao_graph().get_graph().edges}

        assert ("realizar_pesquisa", "preparar_contexto_geracao") in arestas
        assert ("preparar_contexto_geracao", "gerar_texto_apoio") in arestas

    def test_bundle_nao_viaja_no_estado(self):
        """
        Decisão de arquitetura: o `FlowState` NÃO tem campo de bundle. Ele seria
        serializado e revalidado a cada nó, e gravado em disco pelo
        `track_state` — 50–250 KB de inteiro teor pago, dez vezes, num volume
        de logs.
        """
        campos = set(FlowState.model_fields)

        assert "evidence_bundle" not in campos
        assert "jurisprudencia_recuperada" not in campos


class TestImutabilidadeDoMaterialCongelado:
    """
    O invariante que o checklist de aceite (doc 07 §9) queria dizer.

    O item está escrito como *"nenhuma ferramenta é chamada depois do
    congelamento"*, e essa letra é violada de propósito:
    `verificar_legislacao_citada` abre Senado e Planalto depois do freeze. Mas
    ela varre **o texto já produzido** e nada do que traz volta para prompt
    algum.

    O que de fato se quer garantir é mais estreito e mais útil: **nenhum nó
    posterior ao congelamento altera o material de geração**. É esse o defeito
    que arruína uma questão — a pergunta sair de um acórdão e a resposta de
    outro.
    """

    # O que foi congelado e não pode mudar depois.
    MATERIAL_CONGELADO = frozenset(
        {
            "material_ancora",
            "contexto_pesquisa",
            "resumo_evidencia",
            "generation_context_id",
            "generation_context_hash",
        }
    )

    def _nos_posteriores_ao_congelamento(self) -> list[str]:
        from subjective_question_generation.flow.questao_flow import get_questao_graph

        arestas = [(e.source, e.target) for e in get_questao_graph().get_graph().edges]
        seguintes: list[str] = []
        fronteira = ["preparar_contexto_geracao"]
        while fronteira:
            atual = fronteira.pop()
            for origem, destino in arestas:
                if origem == atual and destino not in seguintes and destino != "__end__":
                    seguintes.append(destino)
                    fronteira.append(destino)
        return seguintes

    def _chaves_do_updates(self, nome_no: str) -> set[str]:
        """As chaves que o wrapper devolve ao LangGraph, lidas do fonte."""
        import ast
        import inspect

        from subjective_question_generation.flow import questao_flow

        # Os wrappers são de nível de módulo, então o fonte já vem sem recuo.
        fonte = inspect.getsource(getattr(questao_flow, f"run_{nome_no}"))
        arvore = ast.parse(fonte)

        chaves: set[str] = set()
        for no in ast.walk(arvore):
            alvo = None
            if isinstance(no, ast.Assign) and no.targets:
                alvo = no.targets[0]
            elif isinstance(no, ast.AnnAssign):
                alvo = no.target
            if not (isinstance(alvo, ast.Name) and alvo.id == "updates"):
                continue
            if isinstance(no.value, ast.Dict):
                chaves.update(
                    k.value for k in no.value.keys if isinstance(k, ast.Constant)
                )
        return chaves

    def test_ha_nos_depois_do_congelamento(self):
        """Guarda da própria varredura: sem isto o teste passaria vazio."""
        assert len(self._nos_posteriores_ao_congelamento()) >= 5

    def test_nenhum_no_posterior_reescreve_o_material_congelado(self):
        """
        Varre o grafo real, não uma lista fixa: um nó novo inserido depois do
        congelamento entra nesta verificação sozinho.
        """
        infratores: dict[str, set[str]] = {}
        for nome in self._nos_posteriores_ao_congelamento():
            colisao = self._chaves_do_updates(nome) & self.MATERIAL_CONGELADO
            if colisao:
                infratores[nome] = colisao

        assert not infratores, (
            f"nós posteriores ao congelamento reescrevem material congelado: {infratores}"
        )

    def test_avaliar_gates_nao_toca_no_material(self):
        """
        Verificação comportamental do nó que **lê** o material congelado para
        validar: ler não pode virar escrever.
        """
        import importlib

        no = importlib.import_module(
            "subjective_question_generation.flow.etapas.avaliar_gates"
        )
        state = FlowState(
            disciplina="Direito Civil",
            tipo_questao=TipoQuestao.PADRAO,
            texto_apoio="Caso hipotético.",
            perguntas=["Analise o caso."],
            padrao_resposta="Aplica-se o art. 927 do Código Civil.",
            material_ancora="ÂNCORA CONGELADA — não pode mudar.",
            contexto_pesquisa="contexto congelado",
            generation_context_hash="abc123",
        )
        antes = {campo: getattr(state, campo) for campo in self.MATERIAL_CONGELADO}

        no.avaliar_gates(state, log_results=False)

        assert {campo: getattr(state, campo) for campo in self.MATERIAL_CONGELADO} == antes
