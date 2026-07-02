from pydantic import BaseModel
from typing import Literal

FileScope = Literal['common', 'personal', 'shared']


class KnowledgeFolder(BaseModel):
    id: str
    name: str
    parentId: str | None = None
    scope: FileScope
    color: str | None = None
    ownerId: str | None = None
    isSeed: bool = False


class FolderCreate(BaseModel):
    name: str
    parentId: str | None = None
    scope: FileScope = 'personal'
    color: str | None = None
    ownerId: str | None = None
