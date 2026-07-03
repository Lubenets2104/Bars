from fastapi import APIRouter

from app.schemas.notifications import Notification
from app.services import file_storage

router = APIRouter(prefix='/api/notifications', tags=['notifications'])


@router.get('', response_model=list[Notification])
async def list_notifications(userId: str = 'user-intern'):
    return file_storage.list_notifications(userId)


@router.patch('/{notification_id}/read', response_model=Notification)
async def mark_read(notification_id: str, userId: str = 'user-intern'):
    return file_storage.mark_notification_read(notification_id, userId)
