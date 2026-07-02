from fastapi import APIRouter, Query, Response

from app.schemas.chat import ChatHistoryResponse, ChatMessage, ChatRequest, ChatResponse
from app.services import file_storage, rag_service, tts_service

router = APIRouter(prefix='/api/chat', tags=['chat'])


@router.get('/history', response_model=ChatHistoryResponse)
async def get_history(userId: str = Query('user-intern')):
    return ChatHistoryResponse(messages=[ChatMessage(**item) for item in file_storage.list_chat_history(userId)])


@router.delete('/history', status_code=204)
async def delete_history(userId: str = Query('user-intern')):
    file_storage.clear_chat_history(userId)
    return Response(status_code=204)


@router.post('', response_model=ChatResponse)
async def send_message(payload: ChatRequest, userId: str = Query('user-intern')):
    text = payload.message.strip()

    user_message = ChatMessage(role='user', text=text)

    if not text:
        answer = 'Напишите вопрос, и я попробую найти ответ в доступной вам базе знаний.'
        sources = []
    else:
        answer, hits, metadata = rag_service.answer_question(text, userId)
        source_ids: list[str] = []
        for hit in hits:
            if hit.file_id not in source_ids:
                source_ids.append(hit.file_id)
        sources = [file_storage.get_file(file_id, userId) for file_id in source_ids]

    assistant_message = ChatMessage(role='assistant', text=answer, sources=sources, audioUrl=tts_service.audio_url(answer))
    if text:
        file_storage.append_chat_messages(userId, [
            user_message.model_dump(mode='json'),
            assistant_message.model_dump(mode='json'),
        ])

    return ChatResponse(message=assistant_message)
