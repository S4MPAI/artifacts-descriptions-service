from fastapi import FastAPI

from app.api.routes.descriptions import router as descriptions_router
from app.api.routes.health import router as health_router
from app.core.config import get_settings
from app.ui.routes import router as ui_router

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.include_router(health_router)
app.include_router(descriptions_router, prefix="/api")
app.include_router(ui_router)
