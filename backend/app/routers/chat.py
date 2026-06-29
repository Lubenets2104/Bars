from fastapi import APIRouter, Query

from app.schemas.chat import ChatMessage, ChatRequest, ChatResponse
from app.services import file_storage, rag

router = APIRouter(prefix='/api/chat', tags=['chat'])


@router.post('', response_model=ChatResponse)
async def send_message(payload: ChatRequest, userId: str = Query('user-intern')):
    answer, source_records = rag.ask(payload.message, userId)
    sources = [file_storage.get_file(item['id'], userId) for item in source_records]
    return ChatResponse(message=ChatMessage(role='assistant', text=answer, sources=sources))
