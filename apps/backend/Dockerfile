FROM python:3.12-slim
WORKDIR /app
ENV PYTHONPATH=/app
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=300 --retries=8 --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt
COPY app ./app
COPY alembic.ini .
COPY migrations ./migrations
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed && echo 'BreatheSafe API: http://localhost:8000 | Swagger: http://localhost:8000/docs' && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
