# Imagen del backend de HojaViva para Cloud Run.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOJAVIVA_RAIZ=/app \
    FASTEMBED_CACHE=/app/modelos \
    PORT=8080

WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt

# El modelo de embeddings se descarga al construir, así el arranque no depende de internet.
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', cache_dir='/app/modelos')"

COPY prompts/ prompts/
COPY rag/ rag/
COPY backend/app/ backend/app/

RUN useradd --create-home --uid 10001 hojaviva && chown -R hojaviva /app
USER hojaviva

WORKDIR /app/backend
EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers"]
