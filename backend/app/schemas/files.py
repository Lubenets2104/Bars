from pydantic import BaseModel, Field
from typing import Literal

FileKind = Literal['pdf', 'word', 'excel', 'powerpoint', 'text', 'image', 'archive', 'unknown']
FileStatus = Literal['uploaded', 'processing', 'ready', 'error']
FileScope = Literal['common', 'personal', 'shared']
AccessLevel = Literal['private', 'shared', 'company']


class UploadFileSettings(BaseModel):
    access: AccessLevel = 'private'
    sharedWith: list[str] = Field(default_factory=list)
    sharedWithIds: list[str] = Field(default_factory=list)
    folderId: str | None = None
    scope: FileScope | None = None


class KnowledgeFile(BaseModel):
    id: str
    name: str
    kind: FileKind
    extension: str
    mimeType: str
    size: int
    uploadedAt: str
    status: FileStatus
    folderId: str
    scope: FileScope
    owner: str
    ownerId: str | None = None
    access: AccessLevel
    sharedWith: list[str] = Field(default_factory=list)
    sharedWithIds: list[str] = Field(default_factory=list)
    url: str | None = None
    previewUrl: str | None = None
    textContent: str | None = None
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    isSeed: bool = False
    storageMode: str = 'server'


class FilePermissionsUpdate(BaseModel):
    access: AccessLevel
    sharedWith: list[str] = Field(default_factory=list)
    sharedWithIds: list[str] = Field(default_factory=list)


class FileShareRequest(BaseModel):
    sharedWith: list[str] = Field(default_factory=list)
    sharedWithIds: list[str] = Field(default_factory=list)
