"""
Configuração da busca vetorial — o que impede o RAG de morrer em silêncio.

Contexto: até 17/08/2026 **toda** busca vetorial devolvia zero, sem erro e sem
log. Duas causas independentes:

1. o serviço consultava com `text-embedding-3-large` truncado em 1.536
   dimensões, enquanto a base foi construída com `text-embedding-3-small`
   nativo. Mesma dimensionalidade, espaço vetorial diferente — auto-similaridade
   de 0,0486 contra 1,0000, abaixo do corte de 0,10;
2. o filtro usava a chave `area_direito`, que pertence a outra tabela.

Nenhuma das duas levanta exceção: a busca simplesmente não acha nada. São
exatamente os defeitos que um teste precisa travar, porque não se manifestam.
"""

from __future__ import annotations

import pytest

from subjective_question_generation.tools.supabase_vector_tool import (
    DEFAULT_EMBEDDING_MODEL,
    EMBEDDING_DIMENSIONS,
    METADATA_DISCIPLINE_KEY,
    normalizar_disciplina,
)

pytestmark = pytest.mark.unit


class TestContratoComABaseVetorial:
    def test_modelo_e_o_da_base(self):
        """
        A base `documents` foi construída com text-embedding-3-small (ADR-5 do
        oral_question_generation). Trocar o modelo sem revetorizar recria o
        defeito: similaridade aleatória e busca sempre vazia.
        """
        assert DEFAULT_EMBEDDING_MODEL == "text-embedding-3-small"

    def test_dimensionalidade_e_a_nativa_do_modelo(self):
        assert EMBEDDING_DIMENSIONS == 1536

    def test_chave_de_filtro_e_a_da_tabela_consultada(self):
        """
        `area_direito` é a chave de `legal_documents`, que a RPC não lê.
        `documents` grava `disciplina`.
        """
        assert METADATA_DISCIPLINE_KEY == "disciplina"


class TestNormalizacaoDeDisciplina:
    @pytest.mark.parametrize(
        ("entrada", "esperado"),
        [
            ("Direito do Trabalho", "Direito Do Trabalho"),
            ("Direito Processual do Trabalho", "Direito Processual Do Trabalho"),
        ],
    )
    def test_variantes_de_caixa_sao_convertidas(self, entrada, esperado):
        """
        `MATERIAS` escreve "do" minúsculo; a ingestão gravou "Do". A RPC filtra
        por contenção JSONB, que é sensível a caixa — sem conversão, essas duas
        matérias voltam vazias.
        """
        assert normalizar_disciplina(entrada) == esperado

    @pytest.mark.parametrize(
        "disciplina",
        ["Direito Civil", "Direito Penal", "Direito Constitucional", "Direito Tributário"],
    )
    def test_disciplinas_que_ja_casam_passam_intactas(self, disciplina):
        assert normalizar_disciplina(disciplina) == disciplina

    def test_disciplina_desconhecida_passa_intacta(self):
        """
        Matéria sem entrada no mapa não é barrada — segue e, se não houver
        material, a busca devolve vazio, que é fato apurado e não erro.
        """
        assert normalizar_disciplina("Direito Espacial") == "Direito Espacial"

    def test_entrada_vazia_nao_explode(self):
        assert normalizar_disciplina("") == ""

    def test_comparacao_ignora_espaco_e_caixa(self):
        assert normalizar_disciplina("  direito DO trabalho  ") == "Direito Do Trabalho"


class TestCoberturaDasMaterias:
    def test_toda_materia_do_servico_tem_grafia_definida(self):
        """
        Guarda contra o descasamento silencioso: se alguém acrescentar uma
        matéria a MATERIAS cuja grafia gravada difira, este teste não pega —
        mas ele documenta quais estão cobertas hoje e falha se o mapa de
        normalização for esvaziado por engano.
        """
        from subjective_question_generation.utils.constants import MATERIAS

        # As 12 matérias presentes em `documents` em 17/08/2026.
        presentes = {
            "Direito Administrativo",
            "Direito Constitucional",
            "Direito Processual Civil",
            "Direito Tributário",
            "Direito Civil",
            "Direito Penal",
            "Direito Empresarial",
            "Direito Previdenciário",
            "Direito Ambiental",
            "Direito Financeiro",
            "Direito do Trabalho",
            "Direito Processual do Trabalho",
        }
        assert presentes <= set(MATERIAS), "matéria da base ausente de MATERIAS"

        # As duas que precisam de conversão continuam sendo convertidas.
        assert normalizar_disciplina("Direito do Trabalho") != "Direito do Trabalho"


@pytest.mark.network
@pytest.mark.llm
class TestContraABaseReal:
    """
    Prova de ponta a ponta. Excluída do CI por depender de rede e de cota:

        pytest -m "network"
    """

    def test_documento_encontra_a_si_mesmo(self):
        """
        O teste decisivo. Com o modelo errado a auto-similaridade é 0,0486 e o
        documento não se encontra; com o certo, 1,0000.
        """
        import os

        from supabase import create_client

        from subjective_question_generation.tools.supabase_vector_tool import (
            SUPABASE_RPC_FUNCTION,
            _generate_embedding,
        )

        cliente = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])
        alvo = cliente.table("documents").select("id,content").limit(1).execute().data[0]

        vetor = _generate_embedding(alvo["content"][:8000])
        achados = cliente.rpc(
            SUPABASE_RPC_FUNCTION,
            {"query_embedding": vetor, "match_count": 3, "filter": {}},
        ).execute().data

        assert achados, "a RPC não devolveu nada"
        assert achados[0]["id"] == alvo["id"], "o documento não encontrou a si mesmo"
        assert achados[0]["similarity"] > 0.9
