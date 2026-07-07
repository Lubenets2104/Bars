import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / '.env')
load_dotenv(BACKEND_ROOT / '.env', override=False)

from app.routers import auth, chat, direct_messages, files, folders, meta, notifications, rag, tts
from app.services import file_storage, tts_service

app = FastAPI(title='Bars / OnboardAI Backend', version='0.2.0')

default_origins = [
    'http://localhost:5173',
    'http://127.0.0.1:5173',
    'http://localhost:3000',
    'http://127.0.0.1:3000',
]
extra_origins = [origin.strip() for origin in os.getenv('CORS_ORIGINS', '').split(',') if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=default_origins + extra_origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(files.router)
app.include_router(folders.router)
app.include_router(notifications.router)
app.include_router(direct_messages.router)
app.include_router(meta.router)
app.include_router(rag.router)
app.include_router(tts.router)


@app.on_event('startup')
async def startup() -> None:
    file_storage.init_storage()
    tts_service.preload()


@app.get('/')
async def root():
    return {'message': 'Bars backend is running', 'docs': '/docs', 'health': '/api/health'}


@app.get('/api/health')
async def health():
    return {'status': 'ok'}
