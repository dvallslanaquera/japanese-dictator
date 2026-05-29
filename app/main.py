from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import db
from app.config import AppConfig, load_config
from app.transcribe.base import TranscribeBackend
from app.transcribe.factory import make_backend


def _build_app(cfg: AppConfig, backend: TranscribeBackend) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
        db.init(cfg.db_path)
        # store on app state so routers can access via request.app.state
        app.state.cfg = cfg
        app.state.backend = backend
        yield

    app = FastAPI(title="Japanese Dictation Trainer", lifespan=lifespan)

    # routers — import here to avoid circular imports at module level
    from routers.ingest import router as ingest_router
    from routers.decks import router as decks_router
    from routers.practice import router as practice_router
    from routers.review import router as review_router
    from routers.audio import router as audio_router

    app.include_router(ingest_router)
    app.include_router(decks_router)
    app.include_router(practice_router)
    app.include_router(review_router)
    app.include_router(audio_router)

    static_dir = Path(__file__).parent.parent / "static"
    if static_dir.exists():
        app.mount(
            "/",
            StaticFiles(directory=str(static_dir), html=True),
            name="static",
        )

    return app


_cfg = load_config()
_backend: TranscribeBackend | None = None


def _get_backend() -> TranscribeBackend:
    global _backend
    if _backend is None:
        _backend = make_backend(_cfg)
    return _backend


# module-level app instance for uvicorn
app = _build_app(_cfg, _get_backend())
