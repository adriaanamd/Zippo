FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY pyproject.toml README.md ./
COPY src ./src
COPY alembic.ini ./
COPY alembic ./alembic

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

RUN groupadd --system --gid 10001 zippo && \
    useradd --system --uid 10001 --gid zippo --create-home --shell /usr/sbin/nologin zippo && \
    mkdir -p /app/uploads && \
    chown zippo:zippo /app/uploads

EXPOSE 8000

USER zippo:zippo

CMD ["uvicorn", "zippo.main:app", "--host", "0.0.0.0", "--port", "8000"]
