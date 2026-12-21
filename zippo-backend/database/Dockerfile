FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY packages/zippo-shared ./packages/zippo-shared
COPY services/core-api ./services/core-api
COPY services/mobility-api ./services/mobility-api
COPY database ./database

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir \
      "alembic>=1.14.0" \
      ./packages/zippo-shared \
      ./services/core-api \
      ./services/mobility-api

WORKDIR /app/database

RUN groupadd --system --gid 10001 zippo && \
    useradd --system --uid 10001 --gid zippo --create-home --shell /usr/sbin/nologin zippo

USER zippo:zippo

CMD ["alembic", "upgrade", "head"]
