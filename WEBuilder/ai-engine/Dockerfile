FROM pytorch/pytorch:2.4.1-cuda12.1-cudnn9-runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app/ai-engine

COPY ai-engine/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && \
    apt-get update && apt-get install -y --no-install-recommends curl supervisor && \
    rm -rf /var/lib/apt/lists/*

COPY ai-engine /app/ai-engine
COPY infra /app/infra

RUN mkdir -p /app/storage/checkpoints /app/storage/runs /var/log/supervisor

EXPOSE 8000

CMD ["sh", "-c", "supervisord -c ${AI_SUPERVISOR_CONF:-/app/infra/supervisord-primary.conf}"]

