# Smart Farming Assistant for Google Cloud Run (no TensorFlow: disease detection stays in demo mode)
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN sed -i "s/\r$//" deploy/start.sh && chmod +x deploy/start.sh && useradd -m app && chown -R app /app
USER app

# Cloud Run sets $PORT. One worker + threads, because the database is a single SQLite file.
CMD ["./deploy/start.sh"]
