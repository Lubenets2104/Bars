from fastapi import APIRouter, Query

from app.services import file_storage, rag_service

router = APIRouter(prefix='/api/rag', tags=['rag'])


@router.get('/status')
async def rag_status():
    return rag_service.status()


@router.post('/reindex')
async def reindex_all():
    return rag_service.reindex_all()


@router.post('/files/{file_id}/index')
async def reindex_file(file_id: str, userId: str = Query('user-intern')):
    data = file_storage.read_storage_for_services()
    user = next((item for item in data['users'] if item['id'] == userId), None)
    file_record = next((item for item in data['files'] if item['id'] == file_id), None)
    if not file_record:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail='File not found')
    # Reuse public access check by trying to resolve the file for this user.
    file_storage.get_file(file_id, userId)
    path = file_storage.file_path_for_services(file_record)
    meta = rag_service.index_document(file_record, path)
    chunk_count = meta.get('chunkCount', 0)
    has_embeddings = bool(meta.get('hasEmbeddings'))
    provider = meta.get('embeddingProvider', 'none')
    error = meta.get('embeddingError')
    if chunk_count > 0 and has_embeddings:
        file_record['status'] = 'ready'
        if provider == 'openai':
            file_record['description'] = f'Файл проиндексирован: {chunk_count} чанков, OpenAI embeddings созданы.'
            file_record['tags'] = sorted(set([*file_record.get('tags', []), 'rag', 'поиск', 'openai-embeddings']))
        elif provider == 'local_hash':
            file_record['description'] = f'Файл проиндексирован: {chunk_count} чанков, используется локальный fallback-поиск без затрат API.'
            file_record['tags'] = sorted(set([*file_record.get('tags', []), 'rag', 'поиск', 'local-retrieval']))
        else:
            file_record['description'] = f'Файл проиндексирован: {chunk_count} чанков.'
            file_record['tags'] = sorted(set([*file_record.get('tags', []), 'rag', 'поиск']))
    elif chunk_count > 0:
        extra = f' Ошибка embeddings: {str(error)[:180]}' if error else ''
        file_record['status'] = 'uploaded'
        file_record['description'] = f'Текст извлечён: {chunk_count} чанков, но embeddings ещё не созданы.{extra}'
        file_record['tags'] = sorted(set([*file_record.get('tags', []), 'не проиндексирован']))
    else:
        file_record['status'] = 'uploaded'
        file_record['description'] = 'Не удалось извлечь текст для RAG-поиска. Проверьте формат файла.'
        file_record['tags'] = sorted(set([*file_record.get('tags', []), 'без текста']))
    file_storage.write_storage_for_services(data)
    status = rag_service.status()
    return {
        'file': file_storage.get_file(file_id, userId),
        'index': meta,
        'openaiEnabled': status['openaiEnabled'],
        'openaiCompatibleEnabled': status['openaiCompatibleEnabled'],
        'localEmbeddingsEnabled': status['localEmbeddingsEnabled'],
    }
