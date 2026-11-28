"""ASGI entrypoint for uvicorn."""

from zippo.bootstrap.app import create_app

app = create_app()
