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

app.mount(
    settings.exam_pages_url_prefix,
    StaticFiles(directory=settings.exam_pages_storage_path),
    name="exam-pages",
)
