from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from uuid import uuid4

from app.db import get_db
from app.models import DirectMessage


def _iso_utc(dt: datetime) -> str:
    # В базе метки времени хранятся в UTC, но могут приходить без tzinfo —
    # без смещения фронтенд показывает UTC как локальное время.
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).isoformat()


class SendMessageRequest(BaseModel):
    text: str
    to_user_id: str
    from_user_id: str

router = APIRouter(prefix='/api/direct-messages', tags=['direct-messages'])


@router.get('/history')
async def get_history(
    to_user_id: str = Query(...),
    from_user_id: str = Query(...),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Получить историю переписки между двумя пользователями."""
    stmt = (
        select(DirectMessage)
        .where(
            and_(
                DirectMessage.from_user_id.in_([from_user_id, to_user_id]),
                DirectMessage.to_user_id.in_([from_user_id, to_user_id]),
            )
        )
        .order_by(DirectMessage.created_at.desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    messages = result.scalars().all()
    
    # Просматривает историю from_user_id, поэтому прочитанными помечаются
    # входящие для него сообщения (адресованные from_user_id).
    has_updates = False
    for msg in messages:
        if msg.to_user_id == from_user_id and not msg.is_read:
            msg.is_read = True
            has_updates = True

    if has_updates:
        await db.commit()
    
    return {
        'messages': [
            {
                'id': m.id,
                'role': 'user' if m.from_user_id == from_user_id else 'assistant',
                'text': m.text,
                'createdAt': _iso_utc(m.created_at),
            }
            for m in reversed(messages)
        ]
    }


@router.post('/send')
async def send_message(
    payload: SendMessageRequest,
    db: AsyncSession = Depends(get_db),
):
    """Отправить сообщение."""
    msg = DirectMessage(
        id=str(uuid4()),
        from_user_id=payload.from_user_id,
        to_user_id=payload.to_user_id,
        text=payload.text,
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    
    return {
        'message': {
            'id': msg.id,
            'role': 'user',
            'text': msg.text,
            'createdAt': _iso_utc(msg.created_at),
        }
    }

