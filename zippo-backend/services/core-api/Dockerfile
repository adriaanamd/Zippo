FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY packages/zippo-shared ./packages/zippo-shared
COPY services/core-api ./services/core-api

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir ./packages/zippo-shared ./services/core-api

RUN groupadd --system --gid 10001 zippo && \
    useradd --system --uid 10001 --gid zippo --create-home --shell /usr/sbin/nologin zippo && \
    mkdir -p /app/uploads && \
    chown zippo:zippo /app/uploads

EXPOSE 8001

USER zippo:zippo

CMD ["uvicorn", "core_api.main:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "1", "--limit-concurrency", "64"]
