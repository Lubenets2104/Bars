from __future__ import annotations

import json
from typing import Annotated

from fastapi import APIRouter, File, Form, Query, UploadFile
from fastapi.responses import FileResponse, HTMLResponse

from app.schemas.files import FilePermissionsUpdate, FileShareRequest, KnowledgeFile, UploadFileSettings
from app.services import file_storage

router = APIRouter(prefix='/api/files', tags=['files'])


@router.get('', response_model=list[KnowledgeFile])
async def list_files(userId: str = Query('user-intern')):
    return file_storage.list_files(userId)


@router.post('/upload', response_model=list[KnowledgeFile])
async def upload_files(
    files: Annotated[list[UploadFile], File(description='One or more files to upload')],
    userId: Annotated[str, Form()] = 'user-intern',
    settings: Annotated[str | None, Form(description='JSON array with per-file access/folder settings')] = None,
):
    parsed_settings: list[UploadFileSettings] | None = None
    if settings:
        raw_settings = json.loads(settings)
        parsed_settings = [UploadFileSettings(**item) for item in raw_settings]
    return await file_storage.save_uploads(files, parsed_settings, user_id=userId)


@router.get('/{file_id}', response_model=KnowledgeFile)
async def get_file(file_id: str, userId: str = Query('user-intern')):
    return file_storage.get_file(file_id, userId)


@router.get('/{file_id}/download')
async def download_file(file_id: str, userId: str = Query('user-intern')):
    path, filename, media_type = file_storage.get_download_path(file_id, userId)
    return FileResponse(path, media_type=media_type, filename=filename)


@router.get('/{file_id}/preview')
async def preview_file(file_id: str, userId: str = Query('user-intern')):
    content, media_type, headers = file_storage.build_preview(file_id, userId)
    if not isinstance(content, str):
        return FileResponse(content, media_type=media_type, headers=headers)
    return HTMLResponse(content=content, media_type=media_type)


@router.delete('/{file_id}', status_code=204)
async def delete_file(file_id: str, userId: str = Query('user-intern')):
    file_storage.delete_file(file_id, userId)


@router.patch('/{file_id}/permissions', response_model=KnowledgeFile)
async def update_permissions(file_id: str, payload: FilePermissionsUpdate, userId: str = Query('user-intern')):
    return file_storage.update_permissions(file_id, payload.access, payload.sharedWith, payload.sharedWithIds, user_id=userId)


@router.post('/{file_id}/share', response_model=KnowledgeFile)
async def share_file(file_id: str, payload: FileShareRequest, userId: str = Query('user-intern')):
    return file_storage.share_file(file_id, payload.sharedWith, payload.sharedWithIds, user_id=userId)
