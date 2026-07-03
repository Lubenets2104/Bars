from fastapi import APIRouter, Query

from app.schemas.folders import FolderCreate, KnowledgeFolder
from app.services import file_storage

router = APIRouter(prefix='/api/folders', tags=['folders'])


@router.get('', response_model=list[KnowledgeFolder])
async def list_folders(userId: str = Query('user-intern')):
    return file_storage.list_folders(userId)


@router.post('', response_model=KnowledgeFolder, status_code=201)
async def create_folder(payload: FolderCreate, userId: str = Query('user-intern')):
    return file_storage.create_folder(payload, userId)


@router.delete('/{folder_id}', status_code=204)
async def delete_folder(folder_id: str, userId: str = Query('user-intern')):
    file_storage.delete_folder(folder_id, userId)
