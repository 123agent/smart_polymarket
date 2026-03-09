import asyncio
from contextlib import asynccontextmanager, suppress
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes.admin import router as admin_router
from app.api.routes.health import router as health_router
from app.api.routes.markets import router as markets_router
from app.api.routes.paper import router as paper_router
from app.api.routes.monitor import router as monitor_router
from app.api.routes.signals import router as signals_router
from app.api.routes.ui_ws import router as ui_ws_router
from app.core.config import get_settings
from app.db.init_db import ensure_initialized
from app.main_deps import get_ui_hub


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ensure_initialized()
    task = asyncio.create_task(get_ui_hub().run_periodic_broadcast(get_settings().ws_ui_broadcast_seconds))
    try:
        yield
    finally:
        task.cancel()
        with suppress(BaseException):
            await task


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)
app.include_router(health_router)
app.include_router(admin_router)
app.include_router(markets_router)
app.include_router(paper_router)
app.include_router(monitor_router)
app.include_router(signals_router)
app.include_router(ui_ws_router)
app.mount('/static', StaticFiles(directory='app/static'), name='static')


@app.get('/')
async def root():
    return FileResponse('app/static/index.html')
