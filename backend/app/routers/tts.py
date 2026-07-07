from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.services import tts_service

router = APIRouter(prefix='/api/tts', tags=['tts'])


@router.get('/status')
async def tts_status():
    return tts_service.status()


@router.get('/{audio_id}.{extension}')
async def tts_audio(audio_id: str, extension: str, text: str):
    provider = tts_service.provider_for_extension(extension)
    expected_id = tts_service.audio_id(text, provider)
    if audio_id != expected_id:
        raise HTTPException(status_code=404, detail='Audio id does not match text')
    try:
        path = tts_service.synthesize(text, provider)
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    media_type = 'audio/mpeg' if path.suffix == '.mp3' else 'audio/wav'
    return FileResponse(path, media_type=media_type, filename=path.name)
