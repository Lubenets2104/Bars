from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from uuid import uuid4

from app.db import get_db
from app.models import DirectMessage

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
    
    # Mark as read
    for msg in messages:
        if msg.to_user_id == to_user_id and not msg.is_read:
            msg.is_read = True
    
    await db.commit()
    
    return {
        'messages': [
            {
                'id': m.id,
                'role': 'user' if m.from_user_id == from_user_id else 'assistant',
                'text': m.text,
                'createdAt': m.created_at.isoformat(),
            }
            for m in reversed(messages)
        ]
    }


@router.post('/send')
async def send_message(
    text: str = Query(...),
    to_user_id: str = Query(...),
    from_user_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Отправить сообщение."""
    msg = DirectMessage(
        id=str(uuid4()),
        from_user_id=from_user_id,
        to_user_id=to_user_id,
        text=text,
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    
    return {
        'message': {
            'id': msg.id,
            'role': 'user',
            'text': msg.text,
            'createdAt': msg.created_at.isoformat(),
        }
    }

