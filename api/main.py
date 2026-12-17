"""FastAPI app for the React client and existing RAG backend."""

import os
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.routers.chat import router as chat_router
from api.routers.conversations import router as conversations_router
from api.routers.health import router as health_router
from api.routers.images import router as images_router
from api.routers.projects import router as projects_router
from api.routers.sources import router as sources_router
from config.settings import PROJECT_ROOT, settings

DEFAULT_FRONTEND_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)


def _allowed_origins() -> list[str]:
    configured = os.getenv("FRONTEND_ORIGINS")
    values = (
        [origin.strip() for origin in configured.split(",") if origin.strip()]
        if configured
        else list(DEFAULT_FRONTEND_ORIGINS)
    )
    for origin in values:
        parts = urlsplit(origin)
        if (
            parts.scheme not in {"http", "https"}
            or not parts.netloc
            or parts.path not in {"", "/"}
            or parts.query
            or parts.fragment
            or origin == "*"
        ):
            raise ValueError(
                "FRONTEND_ORIGINS must contain explicit HTTP(S) origins without paths."
            )
    return values


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Knowledge Assistant API",
        description="REST interface to the existing Python RAG services.",
        version="1.0.0",
    )
    app.state.gemini_status = (
        "configured" if settings.gemini_api_key else "needs_setup"
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_allowed_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "X-Client-Session"],
    )
    app.include_router(health_router)
    app.include_router(images_router)
    app.include_router(projects_router)
    app.include_router(sources_router)
    app.include_router(chat_router)
    app.include_router(conversations_router)

    frontend_dist = PROJECT_ROOT / "frontend" / "dist"
    assets = frontend_dist / "assets"
    index_file = frontend_dist / "index.html"
    if assets.is_dir():
        app.mount(
            "/assets",
            StaticFiles(directory=assets),
            name="frontend-assets",
        )

    @app.get("/", include_in_schema=False, response_model=None)
    def frontend() -> FileResponse | dict[str, str]:
        if index_file.is_file():
            return FileResponse(index_file)
        return {
            "name": "AI Knowledge Assistant API",
            "docs": "/docs",
            "frontend": "Run the Vite development server or build frontend/dist.",
        }

    return app


app = create_app()
