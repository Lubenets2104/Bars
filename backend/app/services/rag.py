from __future__ import annotations

import math
import os
import re
from functools import lru_cache
from typing import Any
from uuid import uuid4

import httpx
from fastapi import HTTPException

from app.services import file_storage

API_BASE_URL = os.getenv('OPENAI_COMPATIBLE_BASE_URL', 'https://openrouter.ai/api/v1').rstrip('/')
API_KEY = os.getenv('OPENAI_COMPATIBLE_API_KEY', os.getenv('OPENROUTER_API_KEY', '')).strip()
CHAT_MODEL = os.getenv('OPENAI_COMPATIBLE_CHAT_MODEL', 'openrouter/free')
APP_REFERER = os.getenv('OPENAI_COMPATIBLE_HTTP_REFERER', os.getenv('API_PUBLIC_BASE_URL', 'http://localhost:5173'))
APP_TITLE = os.getenv('OPENAI_COMPATIBLE_APP_TITLE', 'Bars OnboardAI')
API_TIMEOUT = float(os.getenv('OPENAI_COMPATIBLE_TIMEOUT', '120'))
LOCAL_EMBEDDING_MODEL = os.getenv('LOCAL_EMBEDDING_MODEL', 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')
EMBEDDING_MODEL = f'sentence-transformers:{LOCAL_EMBEDDING_MODEL}'
CHUNK_SIZE = int(os.getenv('RAG_CHUNK_SIZE', '1200'))
CHUNK_OVERLAP = int(os.getenv('RAG_CHUNK_OVERLAP', '180'))
TOP_K = int(os.getenv('RAG_TOP_K', '5'))
MIN_RELEVANCE_SCORE = float(os.getenv('RAG_MIN_RELEVANCE_SCORE', '0.4'))
MIN_KEYWORD_OVERLAP = int(os.getenv('RAG_MIN_KEYWORD_OVERLAP', '1'))

STOP_WORDS = {
    'без', 'был', 'была', 'были', 'быть', 'вам', 'вас', 'все', 'где', 'для', 'его', 'если',
    'есть', 'ещё', 'или', 'как', 'кто', 'мне', 'мой', 'моя', 'над', 'нам', 'нас', 'нее',
    'нет', 'них', 'она', 'они', 'оно', 'при', 'про', 'что', 'чем', 'это', 'этот',
    'какой', 'какая', 'какие', 'какое', 'каков', 'какова', 'расскажи', 'напиши',
}

BROAD_DOCUMENT_TERMS = {
    'документ', 'документа', 'файл', 'файла', 'содержание', 'кратко', 'перескажи',
    'опиши', 'описание', 'суть', 'тема', 'тематика',
}


def is_configured() -> bool:
    return bool(API_BASE_URL and CHAT_MODEL)


def _api_headers() -> dict[str, str]:
    headers = {
        'Content-Type': 'application/json',
        'HTTP-Referer': APP_REFERER,
        'X-Title': APP_TITLE,
        'X-OpenRouter-Title': APP_TITLE,
    }
    if API_KEY:
        headers['Authorization'] = f'Bearer {API_KEY}'
    return headers


def _chat_completion(messages: list[dict[str, str]]) -> str | None:
    try:
        with httpx.Client(base_url=API_BASE_URL, timeout=API_TIMEOUT, headers=_api_headers()) as client:
            response = client.post('/chat/completions', json={
                'model': CHAT_MODEL,
                'messages': messages,
                'temperature': 0.2,
                'stream': False,
            })
            response.raise_for_status()
            payload = response.json()
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f'OpenAI-compatible API returned {exc.response.status_code}: {exc.response.text}') from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=f'OpenAI-compatible API is unavailable: {exc}') from exc

    choices = payload.get('choices') or []
    if not choices:
        return None
    message = choices[0].get('message') or {}
    content = message.get('content')
    return content if isinstance(content, str) else None


@lru_cache(maxsize=1)
def _embedding_backend() -> Any:
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(LOCAL_EMBEDDING_MODEL, device='cpu')


def _sentence_transformer_embeddings(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    embeddings = _embedding_backend().encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return [embedding.tolist() for embedding in embeddings]


def _answer_with_context(question: str, chunks: list[dict[str, Any]]) -> str:
    context = '\n\n'.join(
        f'Источник: {chunk["file_name"]}\nФрагмент: {chunk["text"]}'
        for chunk in chunks
    )
    answer = _chat_completion([
        {
            'role': 'system',
            'content': (
                'Ты корпоративный RAG-ассистент. Отвечай на русском языке строго только по предоставленным '
                'фрагментам документов. Не используй общие знания, догадки и внешние факты. Если в фрагментах '
                'нет прямого ответа на вопрос, ответь: "В доступных документах нет ответа на этот вопрос." '
                'Не придумывай даты, имена, суммы, правила и выводы. В конце перечисли использованные источники '
                'коротким списком.'
            ),
        },
        {
            'role': 'user',
            'content': f'Вопрос: {question}\n\nКонтекст:\n{context}',
        },
    ])
    return answer.strip() if answer else _fallback_answer(chunks)


def _fallback_answer(chunks: list[dict[str, Any]]) -> str:
    if not chunks:
        return 'Я не нашёл ответ в доступных документах.'
    lines = ['Нашёл релевантные фрагменты в доступных документах:']
    for chunk in chunks[:3]:
        snippet = re.sub(r'\s+', ' ', chunk['text']).strip()
        if len(snippet) > 360:
            snippet = snippet[:357].rstrip() + '...'
        lines.append(f'- {chunk["file_name"]}: {snippet}')
    if not is_configured():
        lines.append('Для генерации полноценного ответа настройте OpenAI-compatible endpoint.')
    return '\n'.join(lines)


def _split_text(text: str) -> list[str]:
    normalized = re.sub(r'\s+', ' ', text).strip()
    if not normalized:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + CHUNK_SIZE, len(normalized))
        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(normalized):
            break
        start = max(end - CHUNK_OVERLAP, start + 1)
    return chunks


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


def _tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r'[a-zA-Zа-яА-ЯёЁ0-9]{3,}', text.lower())
        if token not in STOP_WORDS
    }


def _token_roots(tokens: set[str]) -> set[str]:
    return {token[:5] if len(token) >= 5 else token for token in tokens}


def _is_broad_document_question(question_tokens: set[str]) -> bool:
    return bool(question_tokens) and question_tokens.issubset(BROAD_DOCUMENT_TERMS)


def _keyword_overlap(question: str, chunk_text: str) -> int:
    question_tokens = _tokens(question)
    if _is_broad_document_question(question_tokens):
        return MIN_KEYWORD_OVERLAP
    return len(_token_roots(question_tokens) & _token_roots(_tokens(chunk_text)))


def index_file(file_record: dict[str, Any], data: dict[str, Any] | None = None) -> int:
    if not is_configured():
        return 0

    storage = data or file_storage._read_storage()
    text = file_storage.extract_file_text(file_record)
    chunks = _split_text(text)
    storage['ragChunks'] = [chunk for chunk in storage.get('ragChunks', []) if chunk.get('fileId') != file_record['id']]
    if not chunks:
        if data is None:
            file_storage._write_storage(storage)
        return 0

    embeddings = _sentence_transformer_embeddings(chunks)
    created = [
        {
            'id': f'rag-{uuid4()}',
            'fileId': file_record['id'],
            'chunkIndex': index,
            'text': chunk,
            'embeddingModel': EMBEDDING_MODEL,
            'embedding': embedding,
        }
        for index, (chunk, embedding) in enumerate(zip(chunks, embeddings))
    ]
    storage['ragChunks'].extend(created)
    if data is None:
        file_storage._write_storage(storage)
    return len(created)


def ensure_accessible_files_indexed(user_id: str) -> None:
    if not is_configured():
        return
    data = file_storage._read_storage()
    user = file_storage._user_by_id(data, user_id)
    indexed_ids = {
        chunk.get('fileId')
        for chunk in data.get('ragChunks', [])
        if chunk.get('embeddingModel') == EMBEDDING_MODEL
    }
    changed = False
    for file_record in data['files']:
        if file_record['id'] in indexed_ids or not file_storage._can_see(file_record, user):
            continue
        created = index_file(file_record, data)
        changed = changed or created > 0
    if changed:
        file_storage._write_storage(data)


def ask(question: str, user_id: str) -> tuple[str, list[dict[str, Any]]]:
    text = question.strip()
    if not text:
        return 'Напишите вопрос, и я попробую найти ответ в доступной базе знаний.', []

    if not is_configured():
        return _metadata_fallback(text, user_id)

    try:
        ensure_accessible_files_indexed(user_id)
    except Exception:
        return _metadata_fallback(text, user_id)
    data = file_storage._read_storage()
    user = file_storage._user_by_id(data, user_id)
    file_by_id = {
        file_record['id']: file_record
        for file_record in data['files']
        if file_storage._can_see(file_record, user)
    }
    try:
        query_embedding = _sentence_transformer_embeddings([text])[0]
    except Exception:
        return _metadata_fallback(text, user_id)
    scored: list[dict[str, Any]] = []
    for chunk in data.get('ragChunks', []):
        file_record = file_by_id.get(chunk.get('fileId'))
        if not file_record or chunk.get('embeddingModel') != EMBEDDING_MODEL:
            continue
        scored.append({
            **chunk,
            'file_name': file_record['name'],
            'score': _cosine_similarity(query_embedding, chunk['embedding']),
            'keyword_overlap': _keyword_overlap(text, chunk['text']),
        })
    scored.sort(key=lambda item: item['score'], reverse=True)
    relevant_chunks = [
        item
        for item in scored
        if item['score'] >= MIN_RELEVANCE_SCORE and item['keyword_overlap'] >= MIN_KEYWORD_OVERLAP
    ][:TOP_K]
    if not relevant_chunks:
        return 'Я не нашёл эту информацию в доступной базе знаний.', []

    unique_sources: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for chunk in relevant_chunks:
        file_record = file_by_id[chunk['fileId']]
        if file_record['id'] in seen_ids:
            continue
        seen_ids.add(file_record['id'])
        unique_sources.append(file_record)
    try:
        return _answer_with_context(text, relevant_chunks), unique_sources
    except HTTPException:
        return _fallback_answer(relevant_chunks), unique_sources


def _metadata_fallback(question: str, user_id: str) -> tuple[str, list[dict[str, Any]]]:
    matches = file_storage.search_accessible_files(question, user_id)
    chunks = [
        {'file_name': item['name'], 'text': item.get('description') or item['name']}
        for item in matches
    ]
    return _fallback_answer(chunks), matches
