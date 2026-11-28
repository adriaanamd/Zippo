"""ASGI entrypoint for uvicorn serving the complete modular monolith."""

from zippo.bootstrap.container import create_full_app

app = create_full_app()
