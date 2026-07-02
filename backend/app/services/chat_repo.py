from __future__ import annotations

import json
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ChatMessage as ChatMessageModel


async def get_history(session: AsyncSession, user_id: str, limit: int = 120) -> list[dict]:
    stmt = (
        select(ChatMessageModel)
        .where(ChatMessageModel.user_id == user_id)
        .order_by(ChatMessageModel.created_at.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    rows = result.scalars().all()
    return [
        {
            'id': row.id,
            'role': row.role,
            'text': row.text,
            'sources': json.loads(row.sources) if row.sources else [],
            'createdAt': row.created_at.isoformat() if row.created_at else None,
        }
        for row in reversed(rows)
    ]


async def append_messages(session: AsyncSession, user_id: str, messages: list[dict]) -> None:
    for msg in messages:
        chat_row = ChatMessageModel(
            id=str(uuid4()),
            user_id=user_id,
            role=msg['role'],
            text=msg['text'],
            sources=json.dumps(msg.get('sources', []), ensure_ascii=False),
        )
        session.add(chat_row)
    await session.commit()


async def clear_history(session: AsyncSession, user_id: str) -> None:
    stmt = ChatMessageModel.__table__.delete().where(ChatMessageModel.user_id == user_id)
    await session.execute(stmt)
    await session.commit()
