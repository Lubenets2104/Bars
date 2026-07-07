from __future__ import annotations

import hashlib
import os
import re
import threading
import wave
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

try:
    import httpx
except Exception:  # pragma: no cover - optional dependency/runtime config
    httpx = None  # type: ignore[assignment]

BASE_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BASE_DIR / 'storage'
TTS_DIR = STORAGE_DIR / 'tts'
TORCH_HUB_DIR = STORAGE_DIR / 'torch_hub'

TTS_ENABLED = os.getenv('TTS_ENABLED', 'true').lower() not in {'0', 'false', 'no', 'off'}
TTS_PROVIDER = os.getenv('TTS_PROVIDER', 'auto').strip().lower()
TTS_PUBLIC_PREFIX = os.getenv('TTS_PUBLIC_PREFIX', '/api/tts')
TTS_MAX_CHARS = int(os.getenv('TTS_MAX_CHARS', '1200'))
TTS_SAMPLE_RATE = int(os.getenv('TTS_SAMPLE_RATE', '24000'))
TTS_PRELOAD_SYNC = os.getenv('TTS_PRELOAD_SYNC', 'true').lower() not in {'0', 'false', 'no', 'off'}
TTS_TIMEOUT = float(os.getenv('TTS_TIMEOUT', '30.0'))
TTS_SPEAKER = os.getenv('SILERO_TTS_SPEAKER', 'baya')
SILERO_LANGUAGE = os.getenv('SILERO_TTS_LANGUAGE', 'ru')
SILERO_MODEL = os.getenv('SILERO_TTS_MODEL', 'v5_5_ru')
SILERO_REPO = os.getenv('SILERO_TTS_REPO', 'snakers4/silero-models')
SILERO_MODEL_PATH = os.getenv('SILERO_TTS_MODEL_PATH', '').strip()
ELEVENLABS_API_KEY = os.getenv('ELEVENLABS_API_KEY', '').strip()
ELEVENLABS_BASE_URL = os.getenv('ELEVENLABS_BASE_URL', 'https://api.elevenlabs.io').rstrip('/')
ELEVENLABS_VOICE_ID = os.getenv('ELEVENLABS_VOICE_ID', 'cgSgspJ2msm6clMCkdW9').strip()
ELEVENLABS_MODEL_ID = os.getenv('ELEVENLABS_MODEL_ID', 'eleven_flash_v2_5').strip()
ELEVENLABS_OUTPUT_FORMAT = os.getenv('ELEVENLABS_OUTPUT_FORMAT', 'mp3_44100_64').strip()
ELEVENLABS_STREAMING = os.getenv('ELEVENLABS_STREAMING', 'false').lower() not in {'0', 'false', 'no', 'off'}
ELEVENLABS_STABILITY = float(os.getenv('ELEVENLABS_STABILITY', '0.45'))
ELEVENLABS_SIMILARITY_BOOST = float(os.getenv('ELEVENLABS_SIMILARITY_BOOST', '0.75'))
ELEVENLABS_OPTIMIZE_STREAMING_LATENCY = os.getenv('ELEVENLABS_OPTIMIZE_STREAMING_LATENCY', '0').strip()

_model_lock = threading.Lock()
_model: Any | None = None
_torch: Any | None = None
_load_error: str | None = None
_elevenlabs_error: str | None = None


def _elevenlabs_available() -> bool:
    return bool(ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID and httpx is not None)


def _active_provider() -> str:
    if TTS_PROVIDER == 'elevenlabs':
        return 'elevenlabs'
    if TTS_PROVIDER == 'silero':
        return 'silero'
    if _elevenlabs_available():
        return 'elevenlabs'
    return 'silero'


def _audio_extension(provider: str | None = None) -> str:
    provider = provider or _active_provider()
    if provider == 'elevenlabs':
        return 'mp3' if ELEVENLABS_OUTPUT_FORMAT.startswith('mp3') else 'audio'
    return 'wav'


def _provider_cache_key(provider: str | None = None) -> str:
    provider = provider or _active_provider()
    if provider == 'elevenlabs':
        return f'elevenlabs:{ELEVENLABS_VOICE_ID}:{ELEVENLABS_MODEL_ID}:{ELEVENLABS_OUTPUT_FORMAT}'
    return f'silero:{SILERO_MODEL}:{TTS_SPEAKER}:{TTS_SAMPLE_RATE}'


def provider_for_extension(extension: str) -> str:
    return 'elevenlabs' if extension.lower().lstrip('.') in {'mp3', 'audio'} else 'silero'


def _truncate_for_tts(text: str) -> str:
    if len(text) <= TTS_MAX_CHARS:
        return text

    cutoff = text[:TTS_MAX_CHARS]
    sentence_matches = list(re.finditer(r'[.!?](?=\s|$)', cutoff))
    if sentence_matches:
        return cutoff[:sentence_matches[-1].end()].strip()

    shortened = cutoff.rsplit(' ', 1)[0].strip()
    return shortened or cutoff.strip()


def _clean_text(text: str) -> str:
    text = re.sub(r'Источники\s*:.*$', '', text, flags=re.IGNORECASE | re.DOTALL).strip()
    text = re.sub(r'```[\s\S]*?```', ' ', text)
    text = re.sub(r'`([^`]+)`', r'\1', text)
    text = re.sub(r'\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)', r'\1', text)
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'^[>#*\-\d.\s]+', '', text, flags=re.MULTILINE)
    text = re.sub(r'[*_~#]+', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return _truncate_for_tts(text)


def audio_id(text: str, provider: str | None = None) -> str:
    clean = _clean_text(text)
    digest = hashlib.sha256(f'{_provider_cache_key(provider)}:{clean}'.encode('utf-8')).hexdigest()
    return digest[:32]


def audio_url(text: str) -> str | None:
    clean = _clean_text(text)
    if not TTS_ENABLED or not clean:
        return None
    provider = _active_provider()
    extension = _audio_extension(provider)
    return f'{TTS_PUBLIC_PREFIX}/{audio_id(clean, provider)}.{extension}?{urlencode({"text": clean})}'


def audio_path(audio_file_id: str, provider: str | None = None) -> Path:
    return TTS_DIR / f'{audio_file_id}.{_audio_extension(provider)}'


def status() -> dict[str, Any]:
    provider = _active_provider()
    return {
        'enabled': TTS_ENABLED,
        'provider': provider,
        'ready': _elevenlabs_available() if provider == 'elevenlabs' else _model is not None,
        'loadError': _load_error,
        'elevenlabsError': _elevenlabs_error,
        'speaker': TTS_SPEAKER,
        'sampleRate': TTS_SAMPLE_RATE,
        'maxChars': TTS_MAX_CHARS,
        'cacheDir': str(TTS_DIR),
        'elevenlabsVoiceId': ELEVENLABS_VOICE_ID if provider == 'elevenlabs' else None,
        'elevenlabsModelId': ELEVENLABS_MODEL_ID if provider == 'elevenlabs' else None,
    }


def preload() -> None:
    if not TTS_ENABLED:
        return
    if _active_provider() == 'elevenlabs':
        return
    if TTS_PRELOAD_SYNC:
        try:
            _load_model()
        except Exception:
            pass
        return

    def worker() -> None:
        try:
            _load_model()
        except Exception:
            pass

    threading.Thread(target=worker, name='silero-tts-preload', daemon=True).start()


def _load_model() -> tuple[Any, Any]:
    global _load_error, _model, _torch

    if _model is not None and _torch is not None:
        return _torch, _model

    with _model_lock:
        if _model is not None and _torch is not None:
            return _torch, _model
        try:
            import torch  # type: ignore[import-not-found]

            torch.set_num_threads(int(os.getenv('SILERO_TTS_THREADS', '2')))
            TORCH_HUB_DIR.mkdir(parents=True, exist_ok=True)
            torch.hub.set_dir(str(TORCH_HUB_DIR))
            if SILERO_MODEL_PATH:
                model = torch.package.PackageImporter(SILERO_MODEL_PATH).load_pickle('tts_models', 'model')
            else:
                model, _ = torch.hub.load(
                    repo_or_dir=SILERO_REPO,
                    model='silero_tts',
                    language=SILERO_LANGUAGE,
                    speaker=SILERO_MODEL,
                    trust_repo=True,
                    verbose=False,
                )
            model.to('cpu')
            _torch = torch
            _model = model
            _load_error = None
            return torch, model
        except Exception as error:  # pragma: no cover - depends on optional runtime/model
            _load_error = str(error)
            raise RuntimeError(f'Silero TTS is not available: {_load_error}') from error


def _to_float_list(audio: Any) -> list[float]:
    if hasattr(audio, 'detach'):
        audio = audio.detach().cpu().flatten().tolist()
    elif hasattr(audio, 'flatten'):
        audio = audio.flatten().tolist()
    return [float(value) for value in audio]


def _write_wav(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(TTS_SAMPLE_RATE)
        frames = bytearray()
        for sample in samples:
            value = max(-1.0, min(1.0, sample))
            frames.extend(int(value * 32767).to_bytes(2, byteorder='little', signed=True))
        output.writeframes(bytes(frames))


def _write_elevenlabs_audio(path: Path, text: str) -> None:
    global _elevenlabs_error

    if not _elevenlabs_available():
        raise RuntimeError('ElevenLabs TTS is not configured')

    path.parent.mkdir(parents=True, exist_ok=True)
    suffix = '/stream' if ELEVENLABS_STREAMING else ''
    url = f'{ELEVENLABS_BASE_URL}/v1/text-to-speech/{ELEVENLABS_VOICE_ID}{suffix}'
    params = {
        'output_format': ELEVENLABS_OUTPUT_FORMAT,
    }
    if ELEVENLABS_STREAMING and ELEVENLABS_OPTIMIZE_STREAMING_LATENCY:
        params['optimize_streaming_latency'] = ELEVENLABS_OPTIMIZE_STREAMING_LATENCY
    payload = {
        'text': text,
        'model_id': ELEVENLABS_MODEL_ID,
        'voice_settings': {
            'stability': ELEVENLABS_STABILITY,
            'similarity_boost': ELEVENLABS_SIMILARITY_BOOST,
        },
    }
    headers = {
        'xi-api-key': ELEVENLABS_API_KEY,
        'Accept': 'audio/mpeg',
        'Content-Type': 'application/json',
    }

    try:
        assert httpx is not None
        timeout = httpx.Timeout(TTS_TIMEOUT, connect=min(TTS_TIMEOUT, 1.0), read=TTS_TIMEOUT, write=min(TTS_TIMEOUT, 1.0))
        with httpx.Client(timeout=timeout) as client:
            if ELEVENLABS_STREAMING:
                with client.stream('POST', url, params=params, json=payload, headers=headers) as response:
                    response.raise_for_status()
                    with path.open('wb') as output:
                        for chunk in response.iter_bytes():
                            if chunk:
                                output.write(chunk)
            else:
                response = client.post(url, params=params, json=payload, headers=headers)
                response.raise_for_status()
                path.write_bytes(response.content)
        _elevenlabs_error = None
    except Exception as error:  # pragma: no cover - depends on external API
        _elevenlabs_error = str(error)
        raise RuntimeError(f'ElevenLabs TTS is not available: {_elevenlabs_error}') from error


def _synthesize_silero(clean: str) -> Path:
    path = audio_path(audio_id(clean, 'silero'), 'silero')
    if path.exists() and path.stat().st_size > 44:
        return path

    _, model = _load_model()
    with _model_lock:
        audio = model.apply_tts(text=clean, speaker=TTS_SPEAKER, sample_rate=TTS_SAMPLE_RATE)
    _write_wav(path, _to_float_list(audio))
    return path


def _synthesize_elevenlabs(clean: str) -> Path:
    path = audio_path(audio_id(clean, 'elevenlabs'), 'elevenlabs')
    if path.exists() and path.stat().st_size > 44:
        return path
    _write_elevenlabs_audio(path, clean)
    return path


def synthesize(text: str, provider: str | None = None) -> Path:
    clean = _clean_text(text)
    if not clean:
        raise ValueError('No text to synthesize')

    provider = provider or _active_provider()
    if provider == 'elevenlabs':
        return _synthesize_elevenlabs(clean)
    return _synthesize_silero(clean)
