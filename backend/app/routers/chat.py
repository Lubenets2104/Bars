from fastapi import APIRouter, Query

from app.schemas.chat import ChatMessage, ChatRequest, ChatResponse
from app.services import file_storage

router = APIRouter(prefix='/api/chat', tags=['chat'])


@router.post('', response_model=ChatResponse)
async def send_message(payload: ChatRequest, userId: str = Query('user-intern')):
    text = payload.message.strip()
    if not text:
        answer = 'Напишите вопрос, и я попробую найти ответ в доступной вам базе знаний.'
        sources = []
    else:
        matches = file_storage.search_accessible_files(text, userId)
        sources = [file_storage.get_file(item['id'], userId) for item in matches]
        if matches:
            names = ', '.join(f'«{item["name"]}»' for item in matches[:3])
            answer = (
                'Я нашёл похожие документы в доступной базе знаний: ' + names + '. '
                'На этапе MVP это простой поиск по метаданным. Следующий шаг — подключить RAG по содержимому документов.'
            )
        else:
            answer = 'Я не нашёл эту информацию в доступной базе знаний. После подключения RAG смогу искать по содержимому документов.'

    return ChatResponse(message=ChatMessage(role='assistant', text=answer, sources=sources))
