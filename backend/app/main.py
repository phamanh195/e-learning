from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routers import api_router
from app.core.config import settings
from app.core.exception_handlers import register_exception_handlers
from app.core.middleware import setup_middleware

app = FastAPI(title="e-learning API")

setup_middleware(app)
register_exception_handlers(app)
app.include_router(api_router)

settings.static_dir.mkdir(parents=True, exist_ok=True)
settings.media_dir.mkdir(parents=True, exist_ok=True)

app.mount(
    settings.static_url,
    StaticFiles(directory=settings.static_dir),
    name="static",
)
app.mount(
    settings.media_url,
    StaticFiles(directory=settings.media_dir),
    name="media",
)
