FROM python:3.14-slim@sha256:ce40764625a4ff50df3548277632e7f96c4e77fe75fa848aae9885476e7df5a4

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
        /app/flow_states \
        /app/outputs

COPY --chown=app:app src/ /app/src/
COPY --chown=app:app pyproject.toml ./

ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV APP_REVISION=${APP_REVISION}

EXPOSE 8888

VOLUME ["/app/debug_logs"]

USER app

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8888/health', timeout=3)"]

STOPSIGNAL SIGTERM

CMD ["python", "-m", "uvicorn", "src.subjective_question_generation.api:app", "--host", "0.0.0.0", "--port", "8888"]
