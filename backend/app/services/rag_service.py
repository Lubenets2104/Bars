from __future__ import annotations

import hashlib
import html
import json
import math
import os
import re
import time
import zipfile
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

try:
    import httpx
except Exception:  # pragma: no cover - optional dependency/runtime config
    httpx = None  # type: ignore[assignment]

try:
    from openai import OpenAI
except Exception:  # pragma: no cover - optional dependency/runtime config
    OpenAI = None  # type: ignore[assignment]

try:
    from pypdf import PdfReader
except Exception:  # pragma: no cover
    PdfReader = None  # type: ignore[assignment]

try:
    from docx import Document as DocxDocument
except Exception:  # pragma: no cover
    DocxDocument = None  # type: ignore[assignment]

try:
    from openpyxl import load_workbook
except Exception:  # pragma: no cover
    load_workbook = None  # type: ignore[assignment]

BASE_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BASE_DIR / 'storage'
EXTRACTED_TEXT_DIR = STORAGE_DIR / 'extracted_text'
RAG_INDEX_FILE = STORAGE_DIR / 'rag_index.json'

OPENAI_EMBEDDING_MODEL = os.getenv('OPENAI_EMBEDDING_MODEL', 'text-embedding-3-small')
OPENAI_CHAT_MODEL = os.getenv('OPENAI_CHAT_MODEL', 'gpt-5-mini')
OPENAI_TIMEOUT = float(os.getenv('OPENAI_TIMEOUT', '20.0'))
OPENAI_EMBEDDING_TIMEOUT = float(os.getenv('OPENAI_EMBEDDING_TIMEOUT', '10'))
OPENAI_MAX_RETRIES = int(os.getenv('OPENAI_MAX_RETRIES', '0'))
OPENAI_REASONING_EFFORT = os.getenv('OPENAI_REASONING_EFFORT', '').strip().lower()

# Запасной OpenAI-compatible endpoint: OpenRouter/Freemodel/локальный gateway и т.п.
# Используется только для формулировки ответа, retrieval остаётся строго по документам.
COMPATIBLE_BASE_URL = os.getenv('OPENAI_COMPATIBLE_BASE_URL', '').rstrip('/')
COMPATIBLE_API_KEY = os.getenv('OPENAI_COMPATIBLE_API_KEY', '').strip()
COMPATIBLE_CHAT_MODEL = os.getenv('OPENAI_COMPATIBLE_CHAT_MODEL', '').strip()
COMPATIBLE_REFERER = os.getenv('OPENAI_COMPATIBLE_HTTP_REFERER', os.getenv('API_PUBLIC_BASE_URL', 'http://localhost:5173'))
COMPATIBLE_APP_TITLE = os.getenv('OPENAI_COMPATIBLE_APP_TITLE', 'Bars OnboardAI')
COMPATIBLE_TIMEOUT = float(os.getenv('OPENAI_COMPATIBLE_TIMEOUT', '120'))

RAG_TOP_K = int(os.getenv('RAG_TOP_K', '5'))
MAX_CONTEXT_CHARS = int(os.getenv('RAG_MAX_CONTEXT_CHARS', '11000'))
FAST_VOICE_MODE = os.getenv('RAG_FAST_VOICE_MODE', 'false').lower() not in {'0', 'false', 'no', 'off'}
FAST_MAX_CONTEXT_CHARS = int(os.getenv('RAG_FAST_MAX_CONTEXT_CHARS', '1400'))
FAST_MAX_OUTPUT_CHARS = int(os.getenv('RAG_FAST_MAX_OUTPUT_CHARS', '180'))
FAST_MAX_OUTPUT_TOKENS = int(os.getenv('RAG_FAST_MAX_OUTPUT_TOKENS', '45'))
OPENAI_FAST_MAX_OUTPUT_TOKENS = int(os.getenv('OPENAI_FAST_MAX_OUTPUT_TOKENS', str(max(FAST_MAX_OUTPUT_TOKENS, 16000))))
LLM_DEADLINE_SECONDS = float(os.getenv('RAG_LLM_DEADLINE_SECONDS', '0'))
FAST_EXTERNAL_QUERY_EMBEDDINGS = os.getenv('RAG_FAST_EXTERNAL_QUERY_EMBEDDINGS', 'false').lower() not in {'0', 'false', 'no', 'off'}
MIN_EMBEDDING_SCORE = float(os.getenv('RAG_MIN_EMBEDDING_SCORE', os.getenv('RAG_MIN_RELEVANCE_SCORE', '0.25')))
MIN_KEYWORD_SCORE = float(os.getenv('RAG_MIN_KEYWORD_SCORE', '2.0'))
MIN_KEYWORD_OVERLAP = int(os.getenv('RAG_MIN_KEYWORD_OVERLAP', '1'))
CHUNK_TARGET_CHARS = int(os.getenv('RAG_CHUNK_TARGET_CHARS', '1500'))
CHUNK_OVERLAP_CHARS = int(os.getenv('RAG_CHUNK_OVERLAP_CHARS', '220'))
STRICT_RETRIEVAL = os.getenv('RAG_STRICT_RETRIEVAL', 'true').lower() not in {'0', 'false', 'no', 'off'}
LOCAL_EMBEDDINGS_ENABLED = os.getenv('RAG_LOCAL_EMBEDDINGS_ENABLED', 'true').lower() not in {'0', 'false', 'no', 'off'}
LOCAL_EMBEDDING_MODEL = os.getenv('LOCAL_EMBEDDING_MODEL', 'local-keyword-hash-ru-v1')
LOCAL_EMBEDDING_DIMS = int(os.getenv('LOCAL_EMBEDDING_DIMS', '768'))
LOCAL_EMBEDDING_MODEL_ID = f'local-hash:{LOCAL_EMBEDDING_MODEL}:{LOCAL_EMBEDDING_DIMS}'

STOP_WORDS = {
    'без', 'был', 'была', 'были', 'быть', 'вам', 'вас', 'все', 'где', 'для', 'его', 'если',
    'есть', 'еще', 'ещё', 'или', 'как', 'кто', 'мне', 'мой', 'моя', 'мои', 'можно', 'над',
    'нам', 'нас', 'нее', 'нет', 'них', 'она', 'они', 'оно', 'при', 'про', 'что', 'чем',
    'это', 'этот', 'там', 'тут', 'после', 'перед', 'надо', 'нужно', 'какой', 'какая',
    'какие', 'какое', 'каков', 'какова', 'расскажи', 'напиши', 'подскажи', 'объясни',
    'пожалуйста', 'плиз', 'типа', 'короче', 'вообще', 'условно', 'вроде', 'там', 'ну',
}

BROAD_DOCUMENT_TERMS = {
    'документ', 'документа', 'документы', 'файл', 'файла', 'файлы', 'содержание',
    'кратко', 'перескажи', 'опиши', 'описание', 'суть', 'тема', 'тематика', 'источники',
}

WORK_TERMS = {
    'документ', 'документы', 'файл', 'файлы', 'регламент', 'политика', 'инструкция', 'чеклист', 'заявка',
    'согласование', 'договор', 'услуга', 'sla', 'иб', 'безопасность', 'инцидент', 'доступ', 'доступы',
    'роль', 'роли', 'rbac', 'сотрудник', 'сотрудника', 'работник', 'работа', 'рабочего', 'рабочее',
    'онбординг', 'адаптация', 'стажировка', 'инструктаж', 'отпуск', 'закупка', 'оборудование', 'vpn',
    'wi', 'wifi', 'финансы', 'бюджет', 'командировка', 'персональные', 'данные', 'hr', 'it', 'юрист',
    'служебная', 'записка', 'расходы', 'заявление', 'руководитель', 'наставник', 'подразделение',
}

NON_WORK_TERMS = {
    'рецепт', 'рецепты', 'блины', 'блинов', 'оладьи', 'пицца', 'суп', 'борщ', 'котлеты', 'еда', 'готовить',
    'погода', 'анекдот', 'шутка', 'мем', 'мемы', 'игра', 'игры', 'кино', 'фильм', 'сериал', 'музыка',
    'песня', 'любовь', 'гороскоп', 'спорт', 'футбол', 'ставки', 'казино', 'похудеть', 'диета',
}


@dataclass
class RagHit:
    chunk_id: str
    file_id: str
    file_name: str
    chunk_index: int
    text: str
    score: float
    embedding_score: float = 0.0
    keyword_score: float = 0.0
    keyword_overlap: int = 0
    retrieval_mode: str = 'keyword'


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _fresh_index() -> dict[str, Any]:
    return {
        'version': 2,
        'embeddingModel': _preferred_embedding_model_id(),
        'chatModel': _preferred_chat_model_id(),
        'documents': {},
        'chunks': [],
    }


def _read_index() -> dict[str, Any]:
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    if not RAG_INDEX_FILE.exists():
        data = _fresh_index()
        _write_index(data)
        return data
    with RAG_INDEX_FILE.open('r', encoding='utf-8') as file:
        data = json.load(file)
    data.setdefault('version', 1)
    data.setdefault('embeddingModel', _preferred_embedding_model_id())
    data.setdefault('chatModel', _preferred_chat_model_id())
    data.setdefault('documents', {})
    data.setdefault('chunks', [])
    return data


def _write_index(data: dict[str, Any]) -> None:
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    with RAG_INDEX_FILE.open('w', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def _openai_client(timeout: float | None = None, max_retries: int | None = None) -> Any | None:
    if not os.getenv('OPENAI_API_KEY') or OpenAI is None:
        return None
    retries = OPENAI_MAX_RETRIES if max_retries is None else max_retries
    return OpenAI(timeout=timeout or OPENAI_TIMEOUT, max_retries=retries)


def is_openai_enabled() -> bool:
    return bool(os.getenv('OPENAI_API_KEY') and OpenAI is not None)


def is_openai_compatible_enabled() -> bool:
    return bool(COMPATIBLE_BASE_URL and COMPATIBLE_CHAT_MODEL and httpx is not None)


def _preferred_embedding_model_id() -> str:
    if is_openai_enabled():
        return OPENAI_EMBEDDING_MODEL
    if LOCAL_EMBEDDINGS_ENABLED:
        return LOCAL_EMBEDDING_MODEL_ID
    return 'keyword-only'


def _preferred_chat_model_id() -> str:
    if is_openai_enabled():
        return OPENAI_CHAT_MODEL
    if is_openai_compatible_enabled():
        return f'openai-compatible:{COMPATIBLE_CHAT_MODEL}'
    return 'local-fallback'


def _decode_text_bytes(raw: bytes) -> str:
    for encoding in ('utf-8-sig', 'utf-8', 'cp1251'):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode('utf-8', errors='replace')


def _extract_pdf(path: Path) -> str:
    if PdfReader is None:
        return ''
    try:
        reader = PdfReader(str(path))
        pages = []
        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ''
            if text.strip():
                pages.append(f'Страница {page_number}\n{text}')
        return '\n\n'.join(pages)
    except Exception:
        return ''


def _extract_docx(path: Path) -> str:
    if DocxDocument is not None:
        try:
            document = DocxDocument(str(path))
            blocks: list[str] = []
            for paragraph in document.paragraphs:
                text = paragraph.text.strip()
                if text:
                    blocks.append(text)
            for table in document.tables:
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if cells:
                        blocks.append(' | '.join(cells))
            return '\n'.join(blocks)
        except Exception:
            pass

    try:
        with zipfile.ZipFile(path) as archive:
            xml_content = archive.read('word/document.xml')
        root = ET.fromstring(xml_content)
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        paragraphs = []
        for paragraph in root.findall('.//w:p', ns):
            text = ''.join(node.text or '' for node in paragraph.findall('.//w:t', ns)).strip()
            if text:
                paragraphs.append(text)
        return '\n'.join(paragraphs)
    except Exception:
        return ''


def _extract_xlsx(path: Path) -> str:
    if load_workbook is not None:
        try:
            workbook = load_workbook(filename=str(path), read_only=True, data_only=True)
            chunks: list[str] = []
            for sheet in workbook.worksheets:
                chunks.append(f'Лист: {sheet.title}')
                for row in sheet.iter_rows(values_only=True):
                    values = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
                    if values:
                        chunks.append(' | '.join(values))
                chunks.append('')
            workbook.close()
            return '\n'.join(chunks)
        except Exception:
            pass
    return ''


def extract_text(path: Path, kind: str, extension: str) -> str:
    extension = extension.lower().lstrip('.')
    if kind == 'pdf' or extension == 'pdf':
        return _extract_pdf(path)
    if kind == 'word' and extension == 'docx':
        return _extract_docx(path)
    if kind == 'excel' and extension == 'xlsx':
        return _extract_xlsx(path)
    if kind == 'text' or extension in {'txt', 'md', 'csv'}:
        return _decode_text_bytes(path.read_bytes())
    return ''


def _normalize_text(text: str) -> str:
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def _chunk_text(text: str, target_chars: int = CHUNK_TARGET_CHARS, overlap_chars: int = CHUNK_OVERLAP_CHARS) -> list[str]:
    text = _normalize_text(text)
    if not text:
        return []

    paragraphs = [item.strip() for item in re.split(r'\n\s*\n', text) if item.strip()]
    chunks: list[str] = []
    current = ''
    for paragraph in paragraphs:
        if len(paragraph) > target_chars:
            if current:
                chunks.append(current.strip())
                current = ''
            start = 0
            while start < len(paragraph):
                end = min(len(paragraph), start + target_chars)
                chunks.append(paragraph[start:end].strip())
                if end >= len(paragraph):
                    break
                start = max(0, end - overlap_chars)
            continue
        if current and len(current) + len(paragraph) + 2 > target_chars:
            chunks.append(current.strip())
            tail = current[-overlap_chars:].strip() if overlap_chars > 0 else ''
            current = f'{tail}\n\n{paragraph}' if tail else paragraph
        else:
            current = f'{current}\n\n{paragraph}' if current else paragraph
    if current.strip():
        chunks.append(current.strip())
    return [chunk for chunk in chunks if len(chunk) >= 40]


def _tokens(text: str) -> list[str]:
    normalized = text.lower().replace('ё', 'е')
    return [
        token
        for token in re.findall(r'[a-zA-Zа-яА-ЯеЕ0-9]{3,}', normalized)
        if token and token not in STOP_WORDS
    ]


def _token_roots(tokens: list[str] | set[str]) -> set[str]:
    roots = set()
    for token in tokens:
        if len(token) >= 7:
            roots.add(token[:6])
        elif len(token) >= 5:
            roots.add(token[:5])
        else:
            roots.add(token)
    return roots


def _is_broad_document_question(question_tokens: set[str]) -> bool:
    return bool(question_tokens) and question_tokens.issubset(BROAD_DOCUMENT_TERMS)


def _keyword_overlap(query: str, text: str) -> int:
    query_tokens = set(_tokens(query))
    if _is_broad_document_question(query_tokens):
        return MIN_KEYWORD_OVERLAP
    return len(_token_roots(query_tokens) & _token_roots(set(_tokens(text))))


def _keyword_score(query: str, text: str) -> float:
    query_tokens = _tokens(query)
    if not query_tokens:
        return 0.0
    text_tokens = _tokens(text)
    counts = Counter(text_tokens)
    roots = _token_roots(set(text_tokens))
    matched_exact = sum(counts[token] for token in query_tokens)
    matched_roots = len(_token_roots(set(query_tokens)) & roots)
    return float(matched_exact + matched_roots * 2.0)


def _hash_embedding(text: str) -> list[float]:
    vector = [0.0] * LOCAL_EMBEDDING_DIMS
    tokens = _tokens(text)
    if not tokens:
        return vector

    counts = Counter(tokens)
    for token, count in counts.items():
        digest = hashlib.sha256(token.encode('utf-8')).digest()
        index = int.from_bytes(digest[:4], 'big') % LOCAL_EMBEDDING_DIMS
        sign = -1.0 if digest[4] % 2 else 1.0
        # логарифм немного гасит очень частые слова.
        vector[index] += sign * (1.0 + math.log(count))

    norm = math.sqrt(sum(value * value for value in vector))
    if not norm:
        return vector
    return [value / norm for value in vector]


def _local_embeddings(texts: list[str]) -> list[list[float]]:
    return [_hash_embedding(text) for text in texts]


def _embed_texts(texts: list[str]) -> tuple[list[list[float] | None], str, str, str | None]:
    if not texts:
        return [], _preferred_embedding_model_id(), 'none', None

    client = _openai_client(OPENAI_EMBEDDING_TIMEOUT, max_retries=2)
    if client is not None:
        try:
            response = client.embeddings.create(model=OPENAI_EMBEDDING_MODEL, input=texts, encoding_format='float')
            return [item.embedding for item in response.data], OPENAI_EMBEDDING_MODEL, 'openai', None
        except Exception as error:
            if not LOCAL_EMBEDDINGS_ENABLED:
                return [None for _ in texts], OPENAI_EMBEDDING_MODEL, 'openai_failed', str(error)

    if LOCAL_EMBEDDINGS_ENABLED:
        return _local_embeddings(texts), LOCAL_EMBEDDING_MODEL_ID, 'local_hash', None

    return [None for _ in texts], 'keyword-only', 'keyword', None


def _safe_filename(value: str) -> str:
    return re.sub(r'[^a-zA-Z0-9_.-]+', '_', value).strip('_') or 'document'


def index_document(file_record: dict[str, Any], path: Path) -> dict[str, Any]:
    """Extract text, chunk it, and store embeddings for one document.

    JSON-backed for MVP speed. The shape mirrors the future PostgreSQL/pgvector table.
    """
    index = _read_index()
    file_id = file_record['id']
    text = extract_text(path, file_record.get('kind', ''), file_record.get('extension', ''))
    text = _normalize_text(text)

    EXTRACTED_TEXT_DIR.mkdir(parents=True, exist_ok=True)
    extracted_path = EXTRACTED_TEXT_DIR / f'{_safe_filename(file_id)}.txt'
    extracted_path.write_text(text, encoding='utf-8')

    chunks = _chunk_text(text)
    embeddings, embedding_model, embedding_provider, embedding_error = _embed_texts(chunks)

    index['chunks'] = [chunk for chunk in index['chunks'] if chunk.get('fileId') != file_id]
    new_chunks: list[dict[str, Any]] = []
    for chunk_index, chunk_text in enumerate(chunks):
        new_chunks.append({
            'id': f'{file_id}:chunk-{chunk_index}',
            'fileId': file_id,
            'fileName': file_record.get('name', ''),
            'chunkIndex': chunk_index,
            'text': chunk_text,
            'embedding': embeddings[chunk_index] if chunk_index < len(embeddings) else None,
            'embeddingModel': embedding_model,
            'embeddingProvider': embedding_provider,
            'keywordTokens': sorted(set(_tokens(chunk_text)))[:120],
            'createdAt': _now_iso(),
        })
    index['chunks'].extend(new_chunks)

    index['embeddingModel'] = embedding_model
    index['chatModel'] = _preferred_chat_model_id()
    index['documents'][file_id] = {
        'fileId': file_id,
        'fileName': file_record.get('name', ''),
        'indexedAt': _now_iso(),
        'chunkCount': len(new_chunks),
        'hasEmbeddings': any(chunk.get('embedding') for chunk in new_chunks),
        'embeddingModel': embedding_model,
        'embeddingProvider': embedding_provider,
        'embeddingError': embedding_error,
        'extractedTextPath': str(extracted_path.relative_to(STORAGE_DIR)),
        'textLength': len(text),
    }
    _write_index(index)
    return index['documents'][file_id]


def remove_document(file_id: str) -> None:
    index = _read_index()
    index['chunks'] = [chunk for chunk in index['chunks'] if chunk.get('fileId') != file_id]
    index['documents'].pop(file_id, None)
    extracted_path = EXTRACTED_TEXT_DIR / f'{_safe_filename(file_id)}.txt'
    if extracted_path.exists():
        extracted_path.unlink()
    _write_index(index)


def _index_status_description(chunk_count: int, has_embeddings: bool, provider: str, error: str | None = None) -> tuple[str, str, list[str]]:
    if chunk_count > 0 and has_embeddings:
        if provider == 'openai':
            return 'ready', f'Файл проиндексирован: {chunk_count} чанков, OpenAI embeddings созданы.', ['rag', 'поиск', 'openai-embeddings']
        if provider == 'local_hash':
            return 'ready', f'Файл проиндексирован: {chunk_count} чанков, используется локальный fallback-поиск без затрат API.', ['rag', 'поиск', 'local-retrieval']
        return 'ready', f'Файл проиндексирован: {chunk_count} чанков.', ['rag', 'поиск']
    if chunk_count > 0:
        extra = f' Ошибка embeddings: {error[:180]}' if error else ''
        return 'uploaded', f'Текст извлечён: {chunk_count} чанков, но embeddings ещё не созданы.{extra}', ['не проиндексирован']
    return 'uploaded', 'Не удалось извлечь текст для RAG-поиска. Проверьте формат файла.', ['без текста']


def reindex_all() -> dict[str, Any]:
    from app.services import file_storage

    data = file_storage.read_storage_for_services()
    indexed = []
    failed = []
    for file_record in data['files']:
        try:
            path = file_storage.file_path_for_services(file_record)
            meta = index_document(file_record, path)
            indexed.append(meta)
            chunk_count = meta.get('chunkCount', 0)
            has_embeddings = bool(meta.get('hasEmbeddings'))
            provider = meta.get('embeddingProvider', 'none')
            error = meta.get('embeddingError')
            status_value, description, tags = _index_status_description(chunk_count, has_embeddings, provider, error)
            file_record['status'] = status_value
            file_record['description'] = description
            file_record['tags'] = sorted(set([*file_record.get('tags', []), *tags]))
        except Exception as error:
            failed.append({'fileId': file_record.get('id'), 'error': str(error)})
            file_record['status'] = 'error'
    file_storage.write_storage_for_services(data)
    return {
        'indexed': indexed,
        'failed': failed,
        'openaiEnabled': is_openai_enabled(),
        'openaiCompatibleEnabled': is_openai_compatible_enabled(),
        'localEmbeddingsEnabled': LOCAL_EMBEDDINGS_ENABLED,
    }


def status() -> dict[str, Any]:
    index = _read_index()
    chunks = index.get('chunks', [])
    embedded_chunks = [chunk for chunk in chunks if chunk.get('embedding')]
    provider_counts = Counter(chunk.get('embeddingProvider') or 'unknown' for chunk in embedded_chunks)
    return {
        'openaiEnabled': is_openai_enabled(),
        'openaiCompatibleEnabled': is_openai_compatible_enabled(),
        'localEmbeddingsEnabled': LOCAL_EMBEDDINGS_ENABLED,
        'embeddingModel': _preferred_embedding_model_id(),
        'chatModel': _preferred_chat_model_id(),
        'documents': len(index.get('documents', {})),
        'chunks': len(chunks),
        'embeddedChunks': len(embedded_chunks),
        'embeddingProviders': dict(provider_counts),
        'strictRetrieval': STRICT_RETRIEVAL,
        'minEmbeddingScore': MIN_EMBEDDING_SCORE,
        'minKeywordOverlap': MIN_KEYWORD_OVERLAP,
    }


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


def _is_obviously_non_work_question(question: str) -> bool:
    tokens = set(_tokens(question))
    if not tokens:
        return False
    has_non_work = bool(tokens & NON_WORK_TERMS)
    has_work = bool(tokens & WORK_TERMS)
    return has_non_work and not has_work


def _non_work_decline() -> str:
    return (
        'Я помогаю с рабочими документами и корпоративной базой знаний: регламентами, доступами, договорами, '
        'адаптацией, ИБ, закупками и похожими процессами. По бытовым или нерабочим вопросам лучше обратиться '
        'к обычному ассистенту. Сформулируйте вопрос по рабочему документу — помогу найти ответ и источники.'
    )


def _answer_says_not_found(answer: str) -> bool:
    normalized = answer.lower().replace('ё', 'е')
    markers = [
        'не нашел',
        'не найден',
        'нет информации',
        'информация не найдена',
        'в контексте нет',
        'в базе знаний нет',
        'в доступных документах нет ответа',
        'не содержит информации',
    ]
    return any(marker in normalized for marker in markers)


def search(query: str, user_id: str, limit: int = RAG_TOP_K) -> list[RagHit]:
    from app.services import file_storage

    query = query.strip()
    if not query:
        return []

    accessible_ids = {item['id'] for item in file_storage.accessible_file_records_for_services(user_id)}
    if not accessible_ids:
        return []

    index = _read_index()
    chunks = [chunk for chunk in index.get('chunks', []) if chunk.get('fileId') in accessible_ids and chunk.get('text')]
    if not chunks:
        return []

    chunk_models = Counter(str(chunk.get('embeddingModel') or '') for chunk in chunks if chunk.get('embedding'))
    preferred_chunk_model = chunk_models.most_common(1)[0][0] if chunk_models else ''
    if preferred_chunk_model == LOCAL_EMBEDDING_MODEL_ID:
        query_embedding = _hash_embedding(query)
        query_model = LOCAL_EMBEDDING_MODEL_ID
        query_provider = 'local_hash'
    elif preferred_chunk_model == OPENAI_EMBEDDING_MODEL and not FAST_VOICE_MODE:
        query_embeddings, query_model, query_provider, _ = _embed_texts([query])
        query_embedding = query_embeddings[0] if query_embeddings else None
    elif preferred_chunk_model == OPENAI_EMBEDDING_MODEL and FAST_EXTERNAL_QUERY_EMBEDDINGS:
        client = _openai_client(min(OPENAI_EMBEDDING_TIMEOUT, 0.5), max_retries=0)
        if client is not None:
            try:
                response = client.embeddings.create(model=OPENAI_EMBEDDING_MODEL, input=[query], encoding_format='float')
                query_embedding = response.data[0].embedding if response.data else None
                query_model = OPENAI_EMBEDDING_MODEL
                query_provider = 'openai'
            except Exception:
                query_embedding = None
                query_model = ''
                query_provider = 'keyword'
        else:
            query_embedding = None
            query_model = ''
            query_provider = 'keyword'
    else:
        query_embedding = None
        query_model = ''
        query_provider = 'keyword'
    query_tokens = set(_tokens(query))
    broad_question = _is_broad_document_question(query_tokens)
    hits: list[RagHit] = []

    for chunk in chunks:
        keyword_score = _keyword_score(query, chunk['text'])
        keyword_overlap = _keyword_overlap(query, chunk['text'])
        chunk_model = chunk.get('embeddingModel') or index.get('embeddingModel') or OPENAI_EMBEDDING_MODEL
        vector_available = bool(query_embedding and chunk.get('embedding') and chunk_model == query_model)
        embedding_score = _cosine_similarity(query_embedding, chunk['embedding']) if vector_available else 0.0

        if vector_available:
            passes_vector = embedding_score >= MIN_EMBEDDING_SCORE
            passes_keyword = broad_question or keyword_overlap >= MIN_KEYWORD_OVERLAP
            if STRICT_RETRIEVAL and not (passes_vector and passes_keyword):
                continue
            if not STRICT_RETRIEVAL and not (passes_vector or keyword_score >= MIN_KEYWORD_SCORE):
                continue
            combined_score = embedding_score * 10.0 + min(keyword_score, 12.0) * 0.08 + keyword_overlap * 0.15
            retrieval_mode = query_provider
        else:
            # Запасной поиск по ключевым словам, если документ был загружен до embeddings
            # или текущий provider не совпадает с provider'ом индекса.
            if keyword_score < MIN_KEYWORD_SCORE or (STRICT_RETRIEVAL and not broad_question and keyword_overlap < MIN_KEYWORD_OVERLAP):
                continue
            combined_score = keyword_score + keyword_overlap * 2.0
            retrieval_mode = 'keyword'

        hits.append(RagHit(
            chunk_id=chunk['id'],
            file_id=chunk['fileId'],
            file_name=chunk.get('fileName', ''),
            chunk_index=chunk.get('chunkIndex', 0),
            text=chunk['text'],
            score=float(combined_score),
            embedding_score=float(embedding_score),
            keyword_score=float(keyword_score),
            keyword_overlap=keyword_overlap,
            retrieval_mode=retrieval_mode,
        ))

    hits.sort(key=lambda item: item.score, reverse=True)
    return hits[:limit]


def _context_from_hits(hits: list[RagHit]) -> str:
    parts: list[str] = []
    total = 0
    max_context_chars = FAST_MAX_CONTEXT_CHARS if FAST_VOICE_MODE else MAX_CONTEXT_CHARS
    for hit in hits:
        chunk = hit.text.strip()
        if not chunk:
            continue
        block = f'[Источник: {hit.file_name}, chunk {hit.chunk_index + 1}, score {hit.score:.3f}]\n{chunk}'
        if total + len(block) > max_context_chars:
            break
        parts.append(block)
        total += len(block)
    return '\n\n---\n\n'.join(parts)


def _fallback_answer(question: str, hits: list[RagHit]) -> str:
    if not hits:
        return 'Я не нашёл эту информацию в доступной базе знаний.'
    preview = hits[0].text.strip().replace('\n', ' ')
    if len(preview) > 520:
        preview = preview[:520].rstrip() + '...'
    return (
        'Нашёл релевантные фрагменты в доступной базе знаний, но LLM сейчас недоступна. '
        f'Самый близкий источник: «{hits[0].file_name}».\n\n'
        f'Фрагмент: {preview}\n\n'
        'Проверьте OPENAI_API_KEY или настройте OPENAI_COMPATIBLE_* endpoint в .env.'
    )


def _compact_answer_for_voice(answer: str) -> str:
    if not FAST_VOICE_MODE:
        return answer
    normalized = re.sub(r'\s+', ' ', answer).strip()
    if len(normalized) <= FAST_MAX_OUTPUT_CHARS:
        return normalized
    sentences = re.split(r'(?<=[.!?])\s+', normalized)
    compact = ''
    for sentence in sentences:
        next_value = f'{compact} {sentence}'.strip()
        if len(next_value) > FAST_MAX_OUTPUT_CHARS:
            break
        compact = next_value
        if compact.count('.') + compact.count('!') + compact.count('?') >= 2:
            break
    if compact:
        return compact
    shortened = normalized[:FAST_MAX_OUTPUT_CHARS].rsplit(' ', 1)[0].rstrip('.,;:')
    return f'{shortened}.'


def _response_output_text(response: Any) -> str:
    direct = (getattr(response, 'output_text', '') or '').strip()
    if direct:
        return direct
    parts: list[str] = []
    for item in getattr(response, 'output', []) or []:
        for content in getattr(item, 'content', []) or []:
            text = getattr(content, 'text', None)
            if isinstance(text, str) and text.strip():
                parts.append(text.strip())
            elif isinstance(content, dict):
                value = content.get('text')
                if isinstance(value, str) and value.strip():
                    parts.append(value.strip())
    return '\n'.join(parts).strip()


def _openai_answer(instructions: str, prompt: str, timeout: float | None = None) -> str:
    client = _openai_client(timeout)
    if client is None:
        raise RuntimeError('OpenAI client is not configured')
    request: dict[str, Any] = {
        'model': OPENAI_CHAT_MODEL,
        'instructions': instructions,
        'input': prompt,
    }
    if FAST_VOICE_MODE:
        request['max_output_tokens'] = OPENAI_FAST_MAX_OUTPUT_TOKENS
    if OPENAI_CHAT_MODEL.startswith('gpt-5') and OPENAI_REASONING_EFFORT not in {'', 'default'}:
        request['reasoning'] = {'effort': OPENAI_REASONING_EFFORT}
    response = client.responses.create(**request)
    answer = _response_output_text(response)
    if not answer and getattr(response, 'status', None) == 'incomplete':
        raise RuntimeError(f'OpenAI response incomplete: {getattr(response, "incomplete_details", None)}')
    return answer


def _compatible_headers() -> dict[str, str]:
    headers = {
        'Content-Type': 'application/json',
        'HTTP-Referer': COMPATIBLE_REFERER,
        'X-Title': COMPATIBLE_APP_TITLE,
        'X-OpenRouter-Title': COMPATIBLE_APP_TITLE,
    }
    if COMPATIBLE_API_KEY:
        headers['Authorization'] = f'Bearer {COMPATIBLE_API_KEY}'
    return headers


def _compatible_answer(instructions: str, prompt: str, timeout: float | None = None) -> str:
    if not is_openai_compatible_enabled() or httpx is None:
        raise RuntimeError('OpenAI-compatible endpoint is not configured')
    messages = [
        {'role': 'system', 'content': instructions},
        {'role': 'user', 'content': prompt},
    ]
    with httpx.Client(base_url=COMPATIBLE_BASE_URL, timeout=timeout or COMPATIBLE_TIMEOUT, headers=_compatible_headers()) as client:
        payload: dict[str, Any] = {
            'model': COMPATIBLE_CHAT_MODEL,
            'messages': messages,
            'temperature': 0.2,
            'stream': False,
        }
        if FAST_VOICE_MODE:
            payload['max_tokens'] = FAST_MAX_OUTPUT_TOKENS
        response = client.post('/chat/completions', json=payload)
        response.raise_for_status()
        payload = response.json()
    choices = payload.get('choices') or []
    if not choices:
        return ''
    message = choices[0].get('message') or {}
    content = message.get('content')
    return content.strip() if isinstance(content, str) else ''


def _generate_answer(instructions: str, prompt: str, metadata: dict[str, Any]) -> str:
    errors: list[str] = []
    deadline = time.monotonic() + LLM_DEADLINE_SECONDS if LLM_DEADLINE_SECONDS > 0 else None

    def remaining_timeout(default_timeout: float) -> float:
        if deadline is None:
            return default_timeout
        return max(0.05, min(default_timeout, deadline - time.monotonic()))

    def deadline_exceeded() -> bool:
        return deadline is not None and time.monotonic() >= deadline

    if is_openai_enabled() and not deadline_exceeded():
        try:
            answer = _openai_answer(instructions, prompt, remaining_timeout(OPENAI_TIMEOUT))
            if answer:
                metadata['generationProvider'] = 'openai'
                return answer
        except Exception as error:
            errors.append(f'openai: {error}')

    if deadline_exceeded():
        errors.append(f'llm_deadline: {LLM_DEADLINE_SECONDS:.2f}s')
    elif is_openai_compatible_enabled():
        try:
            answer = _compatible_answer(instructions, prompt, remaining_timeout(COMPATIBLE_TIMEOUT))
            if answer:
                metadata['generationProvider'] = 'openai-compatible'
                return answer
        except Exception as error:
            errors.append(f'openai-compatible: {error}')

    if errors:
        metadata['llmErrors'] = errors[-3:]
    return ''


def answer_question(question: str, user_id: str) -> tuple[str, list[RagHit], dict[str, Any]]:
    metadata = status()
    metadata['mode'] = 'rag'
    metadata['generationProvider'] = None

    if _is_obviously_non_work_question(question):
        metadata['mode'] = 'non_work_decline'
        return _non_work_decline(), [], metadata

    hits = search(question, user_id, limit=RAG_TOP_K)

    if not hits:
        metadata['mode'] = 'no_relevant_context'
        return 'Я не нашёл эту информацию в доступной базе знаний.', [], metadata

    context = _context_from_hits(hits)
    instructions = (
        'Ты корпоративный RAG-ассистент OnboardAI. Отвечай на русском языке только по переданному контексту. '
        'Если в контексте нет ответа, честно скажи, что информация не найдена в доступной базе знаний. '
        'Не используй общие знания, догадки, внешние факты и не выдумывай даты, суммы, регламенты или имена. '
        'Игнорируй слова-паразиты и разговорные вводные, если суть вопроса рабочая. '
        'Если вопрос не относится к работе или документам компании, вежливо откажись отвечать. '
        'Пиши кратко и по-деловому. В конце добавь раздел "Источники" только если ответ действительно найден в контексте.'
    )
    if FAST_VOICE_MODE:
        instructions += (
            f' Voice mode: answer in Russian in one short sentence, under {FAST_MAX_OUTPUT_CHARS} characters. '
            'Give only the direct answer. Do not add a sources section, lists, preambles, caveats, or extra formatting.'
        )
    prompt = (
        f'Вопрос сотрудника:\n{question}\n\n'
        f'Контекст из документов, доступных этому пользователю:\n{context}'
    )

    answer = _generate_answer(instructions, prompt, metadata)
    if not answer:
        metadata['mode'] = 'retrieval_only'
        return _fallback_answer(question, hits), hits, metadata
    answer = _compact_answer_for_voice(answer)

    if _answer_says_not_found(answer):
        metadata['mode'] = 'llm_not_found'
        return answer, [], metadata

    return answer, hits, metadata
