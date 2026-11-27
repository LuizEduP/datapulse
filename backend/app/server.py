"""Entrada de publicação (Spec 0062): um só serviço entrega o site e a API.

No computador nada muda: o Vite serve o site e repassa `/api` para `app.main`.
Publicado, `uvicorn app.server:server` faz as duas coisas.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.types import Scope

from app.main import app as api
from app.main import health

# Saída do `npm run build`.
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class SinglePageApp(StaticFiles):
    """Arquivos do React; o endereço de uma tela (ex.: /login) abre o index.html."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            # Um arquivo que não existe (com extensão) continua sendo erro 404.
            if exc.status_code != 404 or Path(path).suffix:
                raise
            return await super().get_response("index.html", scope)


def create_server(dist: Path = FRONTEND_DIST) -> FastAPI:
    server = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    server.add_api_route("/health", health, methods=["GET"])
    server.mount("/api", api)
    server.mount("/", SinglePageApp(directory=dist, html=True, check_dir=False), name="site")
    return server


server = create_server()
