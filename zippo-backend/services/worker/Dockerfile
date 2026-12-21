FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY packages/zippo-shared ./packages/zippo-shared
COPY services/worker ./services/worker

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir ./packages/zippo-shared ./services/worker

RUN groupadd --system --gid 10001 zippo && \
    useradd --system --uid 10001 --gid zippo --create-home --shell /usr/sbin/nologin zippo

USER zippo:zippo

CMD ["python", "-m", "worker_service.main"]
