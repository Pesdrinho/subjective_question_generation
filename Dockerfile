# 1. Imagem base
FROM python:3.11-slim

# 2. Definir diretório de trabalho
WORKDIR /app

# 3. Instalar dependências do sistema (se necessário)
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 4. Copiar requirements primeiro (otimização de cache)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copiar código fonte (NOVA ESTRUTURA - src diretamente na raiz)
COPY src/ /app/

# 6. Criar pasta de logs persistente
RUN mkdir -p /app/debug_logs
RUN chmod 777 /app/debug_logs

# 7. Copiar pyproject.toml se existir
COPY pyproject.toml* ./

# 8. Instalar pacote em modo desenvolvimento
RUN pip install -e .

# 9. Variáveis de ambiente
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# 10. Expor porta
EXPOSE 8080

# 11. Volume para logs (opcional)
VOLUME ["/app/debug_logs"]

# 12. Comando de inicialização (USANDO NOVA ESTRUTURA)
CMD ["python", "-m", "uvicorn", "subjective_question_generation.api:app", "--host", "0.0.0.0", "--port", "8080"]