from __future__ import annotations

import html
import json
import mimetypes
import os
import shutil
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4
from xml.etree import ElementTree as ET

from fastapi import HTTPException, UploadFile

from app.schemas.auth import UserProfile
from app.schemas.files import AccessLevel, KnowledgeFile, UploadFileSettings
from app.schemas.folders import FolderCreate, KnowledgeFolder
from app.schemas.notifications import Notification
from app.schemas.tables import MvpSchemaResponse
from app.services.seed_data import DEFAULT_FOLDERS, DEPARTMENTS, ROLES, SCHEMA_DESCRIPTION, USERS

BASE_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BASE_DIR / 'storage'
UPLOADS_DIR = STORAGE_DIR / 'uploads'
STORAGE_FILE = STORAGE_DIR / 'storage.json'
PUBLIC_BASE_URL = os.getenv('API_PUBLIC_BASE_URL', 'http://localhost:8000').rstrip('/')

KIND_BY_EXTENSION: dict[str, str] = {
    'pdf': 'pdf',
    'doc': 'word',
    'docx': 'word',
    'xls': 'excel',
    'xlsx': 'excel',
    'ppt': 'powerpoint',
    'pptx': 'powerpoint',
    'txt': 'text',
    'md': 'text',
    'csv': 'text',
    'png': 'image',
    'jpg': 'image',
    'jpeg': 'image',
    'webp': 'image',
    'gif': 'image',
    'zip': 'archive',
    'rar': 'archive',
    '7z': 'archive',
}


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _fresh_storage() -> dict[str, list[dict[str, Any]]]:
    return {
        'departments': DEPARTMENTS,
        'roles': ROLES,
        'users': USERS,
        'folders': DEFAULT_FOLDERS,
        'files': [],
        'notifications': [],
        'chatMessages': [],
    }


def _normalize_storage(data: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    fresh = _fresh_storage()
    for key, value in fresh.items():
        data.setdefault(key, value)
    # Мягко добавляем новые seed-аккаунты/папки, если storage.json был создан старой версией.
    existing_user_ids = {item.get('id') for item in data['users']}
    data['users'].extend([item for item in USERS if item['id'] not in existing_user_ids])
    existing_folder_ids = {item.get('id') for item in data['folders']}
    data['folders'].extend([item for item in DEFAULT_FOLDERS if item['id'] not in existing_folder_ids])
    return data


def _ensure_storage() -> None:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    if not STORAGE_FILE.exists():
        _write_storage(_fresh_storage())
        return
    data = _read_storage(raw=True)
    normalized = _normalize_storage(data)
    if normalized != data:
        _write_storage(normalized)


def _read_storage(raw: bool = False) -> dict[str, list[dict[str, Any]]]:
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    if not STORAGE_FILE.exists():
        data = _fresh_storage()
        _write_storage(data)
        return data
    with STORAGE_FILE.open('r', encoding='utf-8') as file:
        data = json.load(file)
    return data if raw else _normalize_storage(data)


def _write_storage(data: dict[str, list[dict[str, Any]]]) -> None:
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    with STORAGE_FILE.open('w', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def init_storage() -> None:
    _ensure_storage()


def _extension(filename: str) -> str:
    return Path(filename).suffix.lower().lstrip('.')


def _kind(filename: str) -> str:
    return KIND_BY_EXTENSION.get(_extension(filename), 'unknown')


def _mime(filename: str, fallback: str | None = None) -> str:
    guessed = mimetypes.guess_type(filename)[0]
    return fallback or guessed or 'application/octet-stream'


def _default_folder(scope: str) -> str:
    if scope == 'personal':
        return 'my-docs'
    if scope == 'shared':
        return 'shared-inbox'
    return 'kb-hr'


def _file_path(file_record: dict[str, Any]) -> Path:
    stored_name = file_record.get('storedName')
    if not stored_name:
        raise HTTPException(status_code=404, detail='File content is missing')
    path = UPLOADS_DIR / stored_name
    if not path.exists():
        raise HTTPException(status_code=404, detail='File content is missing')
    return path


def _user_by_id(data: dict[str, Any], user_id: str | None) -> dict[str, Any]:
    user = next((item for item in data['users'] if item['id'] == (user_id or 'user-intern')), None)
    if not user:
        raise HTTPException(status_code=404, detail='User not found')
    return user


def _user_by_name(data: dict[str, Any], name: str) -> dict[str, Any] | None:
    return next((item for item in data['users'] if item.get('name') == name), None)


def _is_admin(user: dict[str, Any]) -> bool:
    return user.get('role') in {'super_admin', 'hr_admin', 'it_admin'}


def _can_publish_company(user: dict[str, Any]) -> bool:
    # По текущей продуктовой логике общую базу знаний пополняет только главный администратор.
    # Остальные сотрудники делятся документами через список получателей.
    return user.get('role') == 'super_admin'


def _has_global_file_access(user: dict[str, Any]) -> bool:
    # В MVP только суперадминистратор видит все личные документы.
    # HR/IT-администраторы могут вести общую базу знаний, но не должны читать
    # приватные файлы сотрудников без явного шаринга.
    return user.get('role') == 'super_admin'


def _can_manage_file(file_record: dict[str, Any], user: dict[str, Any]) -> bool:
    return _has_global_file_access(user) or file_record.get('ownerId') == user['id']




def _is_shared_with(file_record: dict[str, Any], user: dict[str, Any]) -> bool:
    return user['id'] in file_record.get('sharedWithIds', []) or user['name'] in file_record.get('sharedWith', [])


def _viewer_scope(file_record: dict[str, Any], user: dict[str, Any] | None) -> str:
    if not user:
        return file_record.get('scope', 'personal')
    if _has_global_file_access(user) or file_record.get('ownerId') == user['id']:
        return file_record.get('scope', 'personal')
    if file_record.get('access') == 'company':
        return 'common'
    if _is_shared_with(file_record, user):
        return 'shared'
    return file_record.get('scope', 'personal')


def _viewer_folder_id(file_record: dict[str, Any], user: dict[str, Any] | None) -> str:
    scope = _viewer_scope(file_record, user)
    if scope == 'shared' and user:
        return file_record.get('sharedFolderByUserId', {}).get(user['id']) or 'shared-inbox'
    if scope == 'common':
        return file_record.get('folderId') or 'kb-hr'
    return file_record.get('folderId') or _default_folder(scope)


def _can_see(file_record: dict[str, Any], user: dict[str, Any]) -> bool:
    if _has_global_file_access(user):
        return True
    if file_record.get('access') == 'company':
        return True
    if file_record.get('ownerId') == user['id']:
        return True
    if _is_shared_with(file_record, user):
        return True
    return False


def _public_record(file_record: dict[str, Any], viewer: dict[str, Any] | None = None) -> dict[str, Any]:
    public = {key: value for key, value in file_record.items() if key not in {'storedName', 'sharedFolderByUserId'}}
    file_id = public['id']
    public['scope'] = _viewer_scope(file_record, viewer)
    public['folderId'] = _viewer_folder_id(file_record, viewer)
    public['url'] = f'{PUBLIC_BASE_URL}/api/files/{file_id}/download'
    public['previewUrl'] = f'{PUBLIC_BASE_URL}/api/files/{file_id}/preview'
    public.setdefault('storageMode', 'server')
    public.setdefault('isSeed', False)
    public.setdefault('sharedWithIds', [])
    return public


def list_users() -> list[UserProfile]:
    data = _read_storage()
    return [UserProfile(**user) for user in data['users']]


def get_user(user_id: str) -> UserProfile:
    data = _read_storage()
    return UserProfile(**_user_by_id(data, user_id))


def schema_description() -> MvpSchemaResponse:
    data = _read_storage()
    return MvpSchemaResponse(
        storage='MVP: metadata in backend/storage/storage.json, original files in backend/storage/uploads. Later these collections map to PostgreSQL tables.',
        tables=SCHEMA_DESCRIPTION,
        roles=data['roles'],
        departments=data['departments'],
    )


def list_folders(user_id: str = 'user-intern') -> list[KnowledgeFolder]:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    visible_folders: list[dict[str, Any]] = []
    for folder in data['folders']:
        scope = folder.get('scope')
        owner_id = folder.get('ownerId')
        if scope == 'common':
            visible_folders.append(folder)
        elif scope == 'personal' and owner_id in {None, user['id']}:
            visible_folders.append(folder)
        elif scope == 'shared' and owner_id in {None, user['id']}:
            visible_folders.append(folder)
        elif _has_global_file_access(user):
            visible_folders.append(folder)
    return [KnowledgeFolder(**folder) for folder in visible_folders]


def create_folder(payload: FolderCreate, user_id: str = 'user-intern') -> KnowledgeFolder:
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail='Folder name is required')

    data = _read_storage()
    user = _user_by_id(data, user_id)
    if payload.scope == 'common' and not _can_publish_company(user):
        raise HTTPException(status_code=403, detail='Only the knowledge-base owner can create company folders')
    if payload.scope == 'shared':
        raise HTTPException(status_code=403, detail='Shared folders are created automatically when documents are shared')

    folder = {
        'id': f'folder-{uuid4()}',
        'name': name,
        'parentId': payload.parentId,
        'scope': payload.scope,
        'color': payload.color,
        'ownerId': payload.ownerId or (None if payload.scope == 'common' else user['id']),
        'isSeed': False,
    }
    data['folders'].append(folder)
    _write_storage(data)
    return KnowledgeFolder(**folder)


def delete_folder(folder_id: str, user_id: str = 'user-intern') -> None:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    folder = next((item for item in data['folders'] if item['id'] == folder_id), None)
    if not folder:
        raise HTTPException(status_code=404, detail='Folder not found')
    if folder.get('isSeed'):
        raise HTTPException(status_code=400, detail='Seed folders cannot be deleted')
    if folder.get('ownerId') not in {None, user['id']} and not _has_global_file_access(user):
        raise HTTPException(status_code=403, detail='No access to delete this folder')

    fallback_folder_id = _default_folder(folder['scope'])
    for file_record in data['files']:
        if file_record.get('folderId') == folder_id:
            file_record['folderId'] = fallback_folder_id

    data['folders'] = [item for item in data['folders'] if item['id'] != folder_id]
    _write_storage(data)


def list_files(user_id: str = 'user-intern') -> list[KnowledgeFile]:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    visible = [item for item in data['files'] if _can_see(item, user)]
    return [KnowledgeFile(**_public_record(file_record, user)) for file_record in visible]


def get_file(file_id: str, user_id: str = 'user-intern') -> KnowledgeFile:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    file_record = next((item for item in data['files'] if item['id'] == file_id), None)
    if not file_record:
        raise HTTPException(status_code=404, detail='File not found')
    if not _can_see(file_record, user):
        raise HTTPException(status_code=403, detail='No access to this file')
    return KnowledgeFile(**_public_record(file_record, user))


async def save_uploads(
    files: list[UploadFile],
    settings: list[UploadFileSettings] | None = None,
    user_id: str = 'user-intern',
) -> list[KnowledgeFile]:
    if not files:
        raise HTTPException(status_code=400, detail='No files provided')

    data = _read_storage()
    user = _user_by_id(data, user_id)
    created: list[dict[str, Any]] = []

    for index, upload in enumerate(files):
        original_name = Path(upload.filename or 'uploaded_file').name
        extension = _extension(original_name)
        file_id = f'file-{uuid4()}'
        stored_name = f'{file_id}.{extension}' if extension else file_id
        destination = UPLOADS_DIR / stored_name

        with destination.open('wb') as output:
            shutil.copyfileobj(upload.file, output)

        size = destination.stat().st_size
        current_settings = settings[index] if settings and index < len(settings) else UploadFileSettings()
        access: AccessLevel = current_settings.access
        shared_with_ids = list(current_settings.sharedWithIds)
        shared_with_names = list(current_settings.sharedWith)

        # Общую базу знаний пополняет только главный администратор. Для остальных
        # попытка выбрать «Компания» безопасно превращается в личный файл.
        if access == 'company':
            if _can_publish_company(user):
                scope = 'common'
                folder_id = current_settings.folderId or _default_folder('common')
            else:
                access = 'private'
                scope = 'personal'
                folder_id = _default_folder('personal')
                shared_with_ids = []
                shared_with_names = []
        else:
            scope = 'personal'
            folder_id = current_settings.folderId or _default_folder('personal')

        # Фронт оперирует именами коллег. Backend дополнительно резолвит id.
        if access == 'shared':
            for name in list(shared_with_names):
                colleague = _user_by_name(data, name)
                if colleague and colleague['id'] not in shared_with_ids:
                    shared_with_ids.append(colleague['id'])
            for shared_user_id in list(shared_with_ids):
                colleague = _user_by_id(data, shared_user_id)
                if colleague['id'] == user['id']:
                    continue
                if colleague['name'] not in shared_with_names:
                    shared_with_names.append(colleague['name'])
            shared_with_ids = [item for item in shared_with_ids if item != user['id']]
            if not shared_with_ids and not shared_with_names:
                access = 'private'
        if access != 'shared':
            shared_with_ids = []
            shared_with_names = []

        kind = _kind(original_name)
        status = 'error' if kind == 'unknown' else 'uploaded'
        file_record = {
            'id': file_id,
            'name': original_name,
            'kind': kind,
            'extension': extension,
            'mimeType': _mime(original_name, upload.content_type),
            'size': size,
            'uploadedAt': now_iso(),
            'status': status,
            'folderId': folder_id,
            'scope': scope,
            'owner': user['name'],
            'ownerId': user['id'],
            'access': access,
            'sharedWith': shared_with_names,
            'sharedWithIds': shared_with_ids,
            'description': f"Документ загрузил {user['name']}. Доступ и индексирование можно настроить в карточке файла.",
            'tags': ['загрузка', 'документ'],
            'isSeed': False,
            'storageMode': 'server',
            'storedName': stored_name,
        }
        try:
            from app.services import rag_service
            index_meta = rag_service.index_document(file_record, destination)
            chunk_count = index_meta.get('chunkCount', 0)
            has_embeddings = bool(index_meta.get('hasEmbeddings'))
            if chunk_count > 0 and has_embeddings:
                file_record['status'] = 'ready'
                file_record['description'] = f"Документ загрузил {user['name']}. Проиндексирован и готов к AI-поиску."
                file_record['tags'] = ['загрузка', 'документ', 'rag', 'поиск']
            elif chunk_count > 0:
                file_record['status'] = 'uploaded'
                file_record['description'] = (
                    f"Документ загрузил {user['name']}. Текст извлечён, но embeddings ещё не созданы: "
                    'подключите модель и нажмите «Индексировать».'
                )
                file_record['tags'] = ['загрузка', 'документ', 'не проиндексирован']
            else:
                file_record['status'] = 'uploaded'
                file_record['description'] = f"Документ загрузил {user['name']}. Текст для RAG пока не извлечён."
                file_record['tags'] = ['загрузка', 'документ']
        except Exception:
            # Загрузка файла не должна падать, если индексатор или OpenAI временно недоступны.
            file_record['status'] = 'uploaded'
            file_record['description'] = (
                f"Документ загрузил {user['name']}. Файл сохранён, но индексирование не завершилось. "
                'Попробуйте нажать «Индексировать» позже.'
            )
            file_record['tags'] = ['загрузка', 'документ', 'не проиндексирован']

        created.append(file_record)

    _prepare_shared_bundles(data, created, user)
    _create_share_notifications(data, created, user)
    data['files'] = created + data['files']
    _write_storage(data)
    return [KnowledgeFile(**_public_record(item, user)) for item in created]


def _prepare_shared_bundles(data: dict[str, Any], file_records: list[dict[str, Any]], owner: dict[str, Any]) -> None:
    by_recipient: dict[str, list[dict[str, Any]]] = {}
    for file_record in file_records:
        if file_record.get('access') != 'shared':
            continue
        for user_id in file_record.get('sharedWithIds', []):
            if user_id == owner['id']:
                continue
            by_recipient.setdefault(user_id, []).append(file_record)

    for user_id, records in by_recipient.items():
        if len(records) < 2:
            for record in records:
                record.setdefault('sharedFolderByUserId', {})[user_id] = 'shared-inbox'
            continue

        folder_id = f'shared-folder-{uuid4()}'
        folder_name = f'Пакет от {owner["name"]} · {datetime.now(UTC).strftime("%d.%m.%Y %H:%M")}'
        data['folders'].insert(0, {
            'id': folder_id,
            'name': folder_name,
            'parentId': None,
            'scope': 'shared',
            'ownerId': user_id,
            'isSeed': False,
            'systemFolder': True,
        })
        for record in records:
            record.setdefault('sharedFolderByUserId', {})[user_id] = folder_id


def _create_share_notifications(data: dict[str, Any], file_records: list[dict[str, Any]], owner: dict[str, Any]) -> None:
    company_files = [item for item in file_records if item.get('access') == 'company']
    for file_record in company_files:
        for recipient in data['users']:
            if recipient['id'] == owner['id']:
                continue
            data['notifications'].insert(0, {
                'id': f'notice-{uuid4()}',
                'userId': recipient['id'],
                'type': 'company_file_published',
                'title': 'Новый документ в базе знаний',
                'text': f'{owner["name"]} опубликовал документ «{file_record["name"]}» в общей базе знаний.',
                'fileId': file_record['id'],
                'fileIds': [file_record['id']],
                'createdAt': now_iso(),
                'isRead': False,
            })

    by_recipient: dict[str, list[dict[str, Any]]] = {}
    for file_record in file_records:
        if file_record.get('access') != 'shared':
            continue
        for user_id in file_record.get('sharedWithIds', []):
            if user_id == owner['id']:
                continue
            by_recipient.setdefault(user_id, []).append(file_record)

    for user_id, records in by_recipient.items():
        if len(records) > 1:
            folder_id = records[0].get('sharedFolderByUserId', {}).get(user_id)
            folder = next((item for item in data['folders'] if item.get('id') == folder_id), None)
            folder_name = folder.get('name') if folder else 'Входящие документы'
            data['notifications'].insert(0, {
                'id': f'notice-{uuid4()}',
                'userId': user_id,
                'type': 'folder_shared',
                'title': 'Новая папка документов',
                'text': f'{owner["name"]} поделился папкой «{folder_name}» ({len(records)} документа).',
                'folderId': folder_id,
                'fileIds': [item['id'] for item in records],
                'createdAt': now_iso(),
                'isRead': False,
            })
        else:
            file_record = records[0]
            data['notifications'].insert(0, {
                'id': f'notice-{uuid4()}',
                'userId': user_id,
                'type': 'file_shared',
                'title': 'Новый документ доступен',
                'text': f'{owner["name"]} поделился документом «{file_record["name"]}».',
                'fileId': file_record['id'],
                'fileIds': [file_record['id']],
                'createdAt': now_iso(),
                'isRead': False,
            })


def delete_file(file_id: str, user_id: str = 'user-intern') -> None:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    file_record = next((item for item in data['files'] if item['id'] == file_id), None)
    if not file_record:
        raise HTTPException(status_code=404, detail='File not found')
    if not _can_manage_file(file_record, user):
        raise HTTPException(status_code=403, detail='No access to delete this file')

    path = UPLOADS_DIR / file_record.get('storedName', '')
    if path.exists():
        path.unlink()

    try:
        from app.services import rag_service
        rag_service.remove_document(file_id)
    except Exception:
        pass

    data['files'] = [item for item in data['files'] if item['id'] != file_id]
    _write_storage(data)


def update_permissions(file_id: str, access: AccessLevel, shared_with: list[str], shared_with_ids: list[str] | None = None, user_id: str = 'user-intern') -> KnowledgeFile:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    file_record = next((item for item in data['files'] if item['id'] == file_id), None)
    if not file_record:
        raise HTTPException(status_code=404, detail='File not found')
    if not _can_manage_file(file_record, user):
        raise HTTPException(status_code=403, detail='No access to update permissions')

    resolved_ids = list(shared_with_ids or [])
    resolved_names = [name for name in shared_with if name.strip()]

    if access == 'company':
        if _can_publish_company(user):
            resolved_ids = []
            resolved_names = []
            file_record['scope'] = 'common'
            file_record['folderId'] = file_record.get('folderId') if file_record.get('scope') == 'common' else 'kb-hr'
        else:
            access = 'private'

    if access == 'shared':
        for name in list(resolved_names):
            colleague = _user_by_name(data, name)
            if colleague and colleague['id'] not in resolved_ids:
                resolved_ids.append(colleague['id'])
        for colleague_id in list(resolved_ids):
            colleague = _user_by_id(data, colleague_id)
            if colleague['id'] == user['id']:
                continue
            if colleague['name'] not in resolved_names:
                resolved_names.append(colleague['name'])
        resolved_ids = [item for item in resolved_ids if item != user['id']]
        if not resolved_ids and not resolved_names:
            access = 'private'

    if access != 'shared':
        resolved_ids = []
        resolved_names = []
        file_record['sharedFolderByUserId'] = {}
    else:
        file_record.setdefault('sharedFolderByUserId', {})
        for user_id_item in resolved_ids:
            file_record['sharedFolderByUserId'].setdefault(user_id_item, 'shared-inbox')
        for existing_user_id in list(file_record['sharedFolderByUserId'].keys()):
            if existing_user_id not in resolved_ids:
                del file_record['sharedFolderByUserId'][existing_user_id]

    if access in {'private', 'shared'}:
        file_record['scope'] = 'personal'
        file_record['folderId'] = 'my-docs' if file_record.get('folderId') in {'kb-hr', 'kb-it', 'kb-legal', 'kb-finance'} else file_record.get('folderId', 'my-docs')

    file_record['access'] = access
    file_record['sharedWith'] = resolved_names
    file_record['sharedWithIds'] = resolved_ids
    _create_share_notifications(data, [file_record], user)
    _write_storage(data)
    return KnowledgeFile(**_public_record(file_record, user))


def share_file(file_id: str, shared_with: list[str], shared_with_ids: list[str] | None = None, user_id: str = 'user-intern') -> KnowledgeFile:
    people = [person.strip() for person in shared_with if person.strip()]
    ids = [item.strip() for item in (shared_with_ids or []) if item.strip()]
    return update_permissions(file_id, 'shared', people, ids, user_id=user_id)


def get_download_path(file_id: str, user_id: str = 'user-intern') -> tuple[Path, str, str]:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    file_record = next((item for item in data['files'] if item['id'] == file_id), None)
    if not file_record:
        raise HTTPException(status_code=404, detail='File not found')
    if not _can_see(file_record, user):
        raise HTTPException(status_code=403, detail='No access to this file')
    return _file_path(file_record), file_record['name'], file_record.get('mimeType') or _mime(file_record['name'])


def _decode_text_bytes(raw: bytes) -> str:
    for encoding in ('utf-8-sig', 'utf-8', 'cp1251'):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode('utf-8', errors='replace')


def _html_page(title: str, body: str) -> str:
    safe_title = html.escape(title)
    return f'''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{safe_title}</title>
  <style>
    body {{ margin: 0; padding: 32px; font-family: Arial, sans-serif; background: #f6f7fb; color: #172033; }}
    .page {{ max-width: 980px; margin: 0 auto; background: #fff; border: 1px solid #e2e6ef; border-radius: 22px; padding: 34px; box-shadow: 0 16px 50px rgba(29, 39, 64, .08); }}
    h1 {{ margin-top: 0; font-size: 24px; }}
    p {{ line-height: 1.65; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    td, th {{ border: 1px solid #d8deea; padding: 8px 10px; vertical-align: top; }}
    th {{ background: #f1f4f9; }}
    pre {{ white-space: pre-wrap; line-height: 1.55; font-family: Consolas, monospace; }}
  </style>
</head>
<body><main class="page"><h1>{safe_title}</h1>{body}</main></body>
</html>'''


def _docx_preview(path: Path, title: str) -> str:
    try:
        with zipfile.ZipFile(path) as archive:
            xml_content = archive.read('word/document.xml')
    except Exception:
        return _html_page(title, '<p>Не удалось сформировать предпросмотр DOCX. Скачайте оригинал файла.</p>')

    root = ET.fromstring(xml_content)
    namespace = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    paragraphs: list[str] = []
    for paragraph in root.findall('.//w:p', namespace):
        text = ''.join(node.text or '' for node in paragraph.findall('.//w:t', namespace)).strip()
        if text:
            paragraphs.append(f'<p>{html.escape(text)}</p>')
    return _html_page(title, ''.join(paragraphs[:250]) or '<p>Документ не содержит текстового содержимого для предпросмотра.</p>')


def _xlsx_preview(path: Path, title: str) -> str:
    try:
        with zipfile.ZipFile(path) as archive:
            shared_strings: list[str] = []
            if 'xl/sharedStrings.xml' in archive.namelist():
                shared_root = ET.fromstring(archive.read('xl/sharedStrings.xml'))
                shared_strings = [''.join(text_node.text or '' for text_node in item.iter() if text_node.tag.endswith('}t')) for item in shared_root]

            sheet_name = next(name for name in archive.namelist() if name.startswith('xl/worksheets/sheet') and name.endswith('.xml'))
            sheet_root = ET.fromstring(archive.read(sheet_name))
    except Exception:
        return _html_page(title, '<p>Не удалось сформировать предпросмотр XLSX. Скачайте оригинал файла.</p>')

    rows_html: list[str] = []
    for row in sheet_root.iter():
        if not row.tag.endswith('}row'):
            continue
        cells: list[str] = []
        for cell in row:
            if not cell.tag.endswith('}c'):
                continue
            cell_type = cell.attrib.get('t')
            value_node = next((child for child in cell if child.tag.endswith('}v')), None)
            # У пустой ячейки <v/> text равен None — без подстраховки
            # value.isdigit() уронит предпросмотр с AttributeError.
            value = (value_node.text if value_node is not None else '') or ''
            if cell_type == 's' and value.isdigit():
                value = shared_strings[int(value)] if int(value) < len(shared_strings) else value
            cells.append(f'<td>{html.escape(value or "")}</td>')
        if cells:
            rows_html.append(f'<tr>{"".join(cells)}</tr>')
        if len(rows_html) >= 80:
            break
    return _html_page(title, f'<table>{"".join(rows_html)}</table>' if rows_html else '<p>В таблице нет данных для предпросмотра.</p>')


def build_preview(file_id: str, user_id: str = 'user-intern') -> tuple[str | Path, str, dict[str, str] | None]:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    file_record = next((item for item in data['files'] if item['id'] == file_id), None)
    if not file_record:
        raise HTTPException(status_code=404, detail='File not found')
    if not _can_see(file_record, user):
        raise HTTPException(status_code=403, detail='No access to this file')

    path = _file_path(file_record)
    kind = file_record['kind']
    name = file_record['name']

    if kind == 'pdf' or kind == 'image':
        return path, file_record.get('mimeType') or _mime(name), {'Content-Disposition': f'inline; filename="{name}"'}

    if kind == 'text':
        text = _decode_text_bytes(path.read_bytes())
        body = f'<pre>{html.escape(text)}</pre>'
        return _html_page(name, body), 'text/html; charset=utf-8', None

    if kind == 'word' and path.suffix.lower() == '.docx':
        return _docx_preview(path, name), 'text/html; charset=utf-8', None

    if kind == 'excel' and path.suffix.lower() == '.xlsx':
        return _xlsx_preview(path, name), 'text/html; charset=utf-8', None

    return _html_page(name, '<p>Предпросмотр для этого формата пока недоступен. Скачайте оригинал файла.</p>'), 'text/html; charset=utf-8', None


def list_notifications(user_id: str = 'user-intern') -> list[Notification]:
    data = _read_storage()
    _user_by_id(data, user_id)
    return [Notification(**item) for item in data['notifications'] if item.get('userId') == user_id]


def mark_notification_read(notification_id: str, user_id: str = 'user-intern') -> Notification:
    data = _read_storage()
    notice = next((item for item in data['notifications'] if item['id'] == notification_id and item['userId'] == user_id), None)
    if not notice:
        raise HTTPException(status_code=404, detail='Notification not found')
    notice['isRead'] = True
    _write_storage(data)
    return Notification(**notice)


def _public_chat_message(item: dict[str, Any], user_id: str) -> dict[str, Any]:
    message = {key: value for key, value in item.items() if key != 'userId'}
    normalized_sources: list[dict[str, Any]] = []
    for source in message.get('sources', []) or []:
        if isinstance(source, dict) and source.get('id'):
            normalized_sources.append(_public_record(source) if 'storedName' in source else source)
    message['sources'] = normalized_sources
    return message


def list_chat_history(user_id: str = 'user-intern') -> list[dict[str, Any]]:
    data = _read_storage()
    _user_by_id(data, user_id)
    history = [item for item in data.get('chatMessages', []) if item.get('userId') == user_id]
    return [_public_chat_message(item, user_id) for item in history]


def append_chat_messages(user_id: str, messages: list[dict[str, Any]]) -> None:
    data = _read_storage()
    _user_by_id(data, user_id)
    for message in messages:
        stored = dict(message)
        stored['userId'] = user_id
        data.setdefault('chatMessages', []).append(stored)
    # Для MVP ограничиваем историю, чтобы storage.json не разрастался бесконечно.
    user_messages = [item for item in data['chatMessages'] if item.get('userId') == user_id]
    other_messages = [item for item in data['chatMessages'] if item.get('userId') != user_id]
    data['chatMessages'] = other_messages + user_messages[-120:]
    _write_storage(data)


def clear_chat_history(user_id: str = 'user-intern') -> None:
    data = _read_storage()
    _user_by_id(data, user_id)
    data['chatMessages'] = [item for item in data.get('chatMessages', []) if item.get('userId') != user_id]
    _write_storage(data)


def search_accessible_files(query: str, user_id: str = 'user-intern') -> list[dict[str, Any]]:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    needle = query.strip().lower()
    if not needle:
        return []
    results = []
    for file_record in data['files']:
        if not _can_see(file_record, user):
            continue
        haystack = ' '.join([
            file_record.get('name', ''),
            file_record.get('description', ''),
            ' '.join(file_record.get('tags', [])),
            file_record.get('owner', ''),
        ]).lower()
        if any(token in haystack for token in needle.split() if len(token) >= 3):
            results.append(file_record)
    return results[:5]


# Service-level helpers used by the RAG layer. They intentionally return raw dicts/paths
# because the MVP storage is JSON-backed; later this maps to SQLAlchemy repositories.
def read_storage_for_services() -> dict[str, list[dict[str, Any]]]:
    return _read_storage()


def write_storage_for_services(data: dict[str, list[dict[str, Any]]]) -> None:
    _write_storage(data)


def file_path_for_services(file_record: dict[str, Any]) -> Path:
    return _file_path(file_record)


def accessible_file_records_for_services(user_id: str = 'user-intern') -> list[dict[str, Any]]:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    return [item for item in data['files'] if _can_see(item, user)]
