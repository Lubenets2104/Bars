from pydantic import BaseModel, Field
from datetime import datetime, UTC
from uuid import uuid4

from app.schemas.files import KnowledgeFile


class ChatRequest(BaseModel):
    message: str


class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    role: str
    text: str
    createdAt: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    sources: list[KnowledgeFile] = Field(default_factory=list)
    audioUrl: str | None = None


class ChatResponse(BaseModel):
    message: ChatMessage


class ChatHistoryResponse(BaseModel):
    messages: list[ChatMessage] = Field(default_factory=list)
