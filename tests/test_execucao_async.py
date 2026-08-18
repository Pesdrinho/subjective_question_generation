"""
Chave assíncrona do fluxo.

Os clientes das fontes jurídicas oficiais são `httpx.AsyncClient`, e um único
nó `async` torna `app.invoke()` inválido — o grafo inteiro passa a exigir
`ainvoke`. A conversão foi feita **com todos os nós ainda síncronos**,
justamente para ser verificável isoladamente: se algo quebrar aqui, é a troca
de `invoke` por `ainvoke`, não um nó novo.

Nó síncrono continua funcionando sob `ainvoke`: o LangGraph o envolve em
`RunnableCallable` e o despacha ao executor padrão, sem bloquear o loop.
"""

from __future__ import annotations

import asyncio
import inspect

import pytest

from subjective_question_generation import flow_executor
from subjective_question_generation.flow import questao_flow

pytestmark = pytest.mark.unit


def _metodos_chamados(alvo) -> set[str]:
    """
    Nomes de métodos efetivamente CHAMADOS no código de `alvo`.

    Por AST, e não por busca no texto: docstrings e comentários deste projeto
    citam `invoke`, `run_in_executor` e `get_event_loop` justamente para
    explicar por que não são mais usados.
    """
    import ast
    import textwrap

    arvore = ast.parse(textwrap.dedent(inspect.getsource(alvo)))
    return {
        no.func.attr
        for no in ast.walk(arvore)
        if isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute)
    }


class TestFormaDasFuncoes:
    def test_a_primitiva_e_assincrona(self):
        assert inspect.iscoroutinefunction(questao_flow.arun_flow)
        assert inspect.iscoroutinefunction(flow_executor.arun_flow)

    def test_a_fachada_e_sincrona(self):
        assert not inspect.iscoroutinefunction(questao_flow.run_flow)
        assert not inspect.iscoroutinefunction(flow_executor.run_flow)

    def test_run_flow_async_continua_existindo(self):
        """`api.py` a usa nos três endpoints; renomear quebraria a API."""
        assert inspect.iscoroutinefunction(flow_executor.run_flow_async)

    def test_o_grafo_e_dirigido_por_ainvoke(self):
        """
        `app.invoke()` sobreviveria enquanto todos os nós fossem síncronos e
        quebraria no primeiro nó `async` — em produção, não no teste.

        A verificação é por AST, não por busca no texto: docstring e
        comentário mencionam `invoke` de propósito.
        """
        assert _metodos_chamados(questao_flow.arun_flow) >= {"ainvoke"}
        assert "invoke" not in _metodos_chamados(questao_flow.arun_flow)


class TestGuardaContraEventLoop:
    """
    `asyncio.run()` dentro de um loop em execução levanta um RuntimeError cuja
    mensagem não diz o que fazer. A guarda troca isso por uma instrução.
    """

    async def test_fachada_do_executor_recusa_dentro_de_loop(self):
        with pytest.raises(RuntimeError, match="arun_flow"):
            flow_executor.run_flow({"disciplina": "Direito Civil", "tipo_questao": "padrao"})

    async def test_fachada_do_grafo_recusa_dentro_de_loop(self):
        with pytest.raises(RuntimeError, match="arun_flow"):
            questao_flow.run_flow(disciplina="Direito Civil", tipo_questao="padrao")

    def test_fachada_funciona_fora_de_loop(self, monkeypatch):
        """Fora de um loop ela deve executar, não levantar."""
        chamadas = {"n": 0}

        async def falso_arun_flow(*_a, **_k):
            chamadas["n"] += 1
            return {"status": "success"}

        monkeypatch.setattr(flow_executor, "arun_flow", falso_arun_flow)

        resultado = flow_executor.run_flow({"disciplina": "x", "tipo_questao": "padrao"})

        assert resultado == {"status": "success"}
        assert chamadas["n"] == 1


class TestSemThreadPoolIntermediario:
    async def test_run_flow_async_aguarda_direto(self, monkeypatch):
        """
        Antes despachava para `loop.run_in_executor`. Com o grafo em `ainvoke`
        a thread intermediária deixou de ser necessária — e com ela saiu o
        `asyncio.get_event_loop()` dentro de corrotina, depreciado desde 3.12.
        """
        recebido = {}

        async def falso_arun_flow(entrada):
            recebido["entrada"] = entrada
            return {"status": "success"}

        monkeypatch.setattr(flow_executor, "arun_flow", falso_arun_flow)

        resultado = await flow_executor.run_flow_async({"disciplina": "Direito Civil"})

        assert resultado == {"status": "success"}
        assert recebido["entrada"] == {"disciplina": "Direito Civil"}

    def test_nao_ha_mais_despacho_para_thread(self):
        chamadas = _metodos_chamados(flow_executor)
        assert "run_in_executor" not in chamadas
        assert "get_event_loop" not in chamadas


class TestIsolamentoEntreExecucoesConcorrentes:
    """
    O `ainvoke` torna a concorrência real: a API já expõe
    `/gerar-questao-async`, e duas gerações podem estar em voo no mesmo
    processo. Com um rastreador global de módulo elas gravariam o rastro uma da
    outra.
    """

    async def test_rastreadores_nao_se_misturam(self):
        from subjective_question_generation.flow_logging.state_tracker import (
            initialize_state_tracking,
            tracker_atual,
        )

        async def executar(nome: str) -> str:
            initialize_state_tracking(nome)
            await asyncio.sleep(0)  # força intercalação real
            visto = tracker_atual()
            await asyncio.sleep(0)
            return visto.execution_id

        a, b = await asyncio.gather(executar("exec-A"), executar("exec-B"))

        assert (a, b) == ("exec-A", "exec-B")

    async def test_contexto_chega_ao_no_sincrono_do_grafo(self):
        """
        Um nó síncrono roda numa thread do executor. O ContextVar precisa
        continuar visível lá dentro — é onde `track_state` é chamado.

        Isso NÃO é automático: `loop.run_in_executor(None, fn)` cru **não**
        propaga contexto. Quem propaga é o helper do LangChain, que despacha
        `partial(copy_context().run, fn)` — e é por ele que o LangGraph passa.
        Por isso o teste exercita o caminho real, com um grafo de verdade, e
        não a API crua do asyncio.
        """
        from langgraph.graph import END, StateGraph
        from typing_extensions import TypedDict

        from subjective_question_generation.flow_logging.state_tracker import (
            initialize_state_tracking,
            tracker_atual,
        )

        class Estado(TypedDict):
            visto: str

        def no_sincrono(estado: Estado) -> Estado:
            atual = tracker_atual()
            return {"visto": atual.execution_id if atual else "PERDIDO"}

        grafo = StateGraph(Estado)
        grafo.add_node("etapa", no_sincrono)
        grafo.set_entry_point("etapa")
        grafo.add_edge("etapa", END)

        initialize_state_tracking("exec-contexto")
        resultado = await grafo.compile().ainvoke({"visto": ""})

        assert resultado["visto"] == "exec-contexto"
