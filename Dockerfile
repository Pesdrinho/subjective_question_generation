# =============================================================================
# base — dependências de produção e o código do serviço
# =============================================================================
FROM python:3.11-slim@sha256:90744cff8f32887f075c47d747a173ff333e9e98801667af93c357fa9f5e28ff AS base

ARG APP_REVISION=unknown

WORKDIR /app

COPY requirements.txt .
RUN apt-get update \
    && apt-get install --yes --no-install-recommends gcc libgomp1 \
    && pip install --no-cache-dir -r requirements.txt \
    && apt-get purge --yes --auto-remove gcc \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /app --shell /usr/sbin/nologin app \
    && install -d --owner app --group app --mode 0750 \
        /app/debug_logs \
        /app/.cache/research \
        /app/flow_states \
        /app/outputs

COPY --chown=app:app src/ /app/src/
COPY --chown=app:app pyproject.toml ./

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV APP_REVISION=${APP_REVISION}


# =============================================================================
# testing — lint e suíte, contra as dependências REAIS da imagem
# =============================================================================
#
# Este estágio existe por um motivo concreto. Até 18/08/2026, `requirements.txt`
# declarava `langgraph>=0.2.50` enquanto o ambiente local tinha 1.0.8 — e em
# 0.2.x o kwarg de `add_node` é `retry=`, não `retry_policy=`. Um trabalho
# assim passa em toda a suíte local e quebra **só no container**, em produção.
#
# Rodar a suíte aqui dentro é o que fecha essa lacuna: ela exercita exatamente
# as versões que a imagem instalou, não as do `.venv` de quem escreveu o código.
#
# Os testes rodam num `RUN`, então **falha de teste falha o build**. Não há
# como publicar uma imagem cuja suíte não passa.
FROM base AS testing

COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY pytest.ini ./
COPY tests/ /app/tests/

# `scripts/` entra SÓ neste estágio (a imagem de produção não o carrega).
#
# O harness de medição é contrato, não ferramenta auxiliar: os testes de
# `test_gates_observacao.py::TestContratoComOHarness` carregam
# `harness_baseline.py` e afirmam que ele consegue ler as chaves que o bloco de
# auditoria emite. Sem o diretório aqui, esses três testes falham por
# `FileNotFoundError` — e desligá-los tiraria do gate do build exatamente a
# verificação de que a métrica não voltou a "não medido".
COPY scripts/ /app/scripts/

# Lint sobre o que está DENTRO da imagem.
RUN ruff check src tests scripts

# Marcadores `network` e `llm` ficam de fora: o CI não tem credencial nem
# acesso às fontes, e teste que depende de rede num pipeline vira falha
# intermitente — que é como se ensina uma equipe a ignorar o CI.
RUN pytest -m "not network and not llm" --no-header -q


# =============================================================================
# production — imagem final, sem ferramenta de teste
# =============================================================================
FROM base AS production

EXPOSE 8888

VOLUME ["/app/debug_logs", "/app/.cache/research"]

USER app

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8888/health', timeout=3)"]

STOPSIGNAL SIGTERM

CMD ["python", "-m", "uvicorn", "src.subjective_question_generation.api:app", "--host", "0.0.0.0", "--port", "8888"]
