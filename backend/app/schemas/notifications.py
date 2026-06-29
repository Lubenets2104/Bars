from pydantic import BaseModel


class Notification(BaseModel):
    id: str
    userId: str
    type: str
    title: str
    text: str
    fileId: str | None = None
    folderId: str | None = None
    fileIds: list[str] | None = None
    createdAt: str
    isRead: bool = False
