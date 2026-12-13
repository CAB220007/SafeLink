from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import settings
from app.database import Base, engine

from app import models  # noqa: F401
from app.routers import auth, contacts, devices, alarm


BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title='SOS Button API',
    version='0.1.0',
    lifespan=lifespan,
)

app.mount('/static', StaticFiles(directory=BASE_DIR / 'static'), name='static')
templates = Jinja2Templates(directory=str(BASE_DIR / 'templates'))

app.include_router(auth.router)
app.include_router(contacts.router)
app.include_router(devices.router)
app.include_router(alarm.router)


@app.get('/health')
async def health():
    return {'status': 'ok', 'env': settings.APP_ENV}


@app.get('/status')
async def status():
    return {
        'database': 'ok',
        'email': bool(settings.MAIL_USERNAME and settings.MAIL_PASSWORD),
        'sms': bool(settings.TWILIO_SID and settings.TWILIO_TOKEN),
        'env': settings.APP_ENV,
    }


@app.get('/', response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request, 'login.html')


@app.get('/dashboard', response_class=HTMLResponse)
async def dashboard_page(request: Request):
    return templates.TemplateResponse(request, 'dashboard.html')
