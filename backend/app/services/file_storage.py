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
        'ragChunks': [],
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
    return 'my-docs' if scope == 'personal' else 'kb-hr'


def _file_path(file_record: dict[str, Any]) -> Path:
    stored_name = file_record.get('storedName')
    if not stored_name:
        raise HTTPException(status_code=404, detail='File content is missing')
    path = UPLOADS_DIR / stored_name
    if not path.exists():
        raise HTTPException(status_code=404, detail='File content is missing')
    return path


def extract_file_text(file_record: dict[str, Any]) -> str:
    path = _file_path(file_record)
    kind = file_record.get('kind')
    extension = path.suffix.lower()

    if kind == 'text':
        return _decode_text_bytes(path.read_bytes())

    if kind == 'word' and extension == '.docx':
        with zipfile.ZipFile(path) as archive:
            xml_content = archive.read('word/document.xml')
        root = ET.fromstring(xml_content)
        namespace = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        paragraphs: list[str] = []
        for paragraph in root.findall('.//w:p', namespace):
            text = ''.join(node.text or '' for node in paragraph.findall('.//w:t', namespace)).strip()
            if text:
                paragraphs.append(text)
        return '\n'.join(paragraphs)

    if kind == 'excel' and extension == '.xlsx':
        with zipfile.ZipFile(path) as archive:
            shared_strings: list[str] = []
            if 'xl/sharedStrings.xml' in archive.namelist():
                shared_root = ET.fromstring(archive.read('xl/sharedStrings.xml'))
                shared_strings = [''.join(text_node.text or '' for text_node in item.iter() if text_node.tag.endswith('}t')) for item in shared_root]

            values: list[str] = []
            sheet_names = [
                name for name in archive.namelist()
                if name.startswith('xl/worksheets/sheet') and name.endswith('.xml')
            ]
            for sheet_name in sheet_names:
                sheet_root = ET.fromstring(archive.read(sheet_name))
                for cell in sheet_root.iter():
                    if not cell.tag.endswith('}c'):
                        continue
                    value_node = next((child for child in cell if child.tag.endswith('}v')), None)
                    if value_node is None or value_node.text is None:
                        continue
                    value = value_node.text
                    if cell.attrib.get('t') == 's' and value.isdigit() and int(value) < len(shared_strings):
                        value = shared_strings[int(value)]
                    if value.strip():
                        values.append(value.strip())
            return '\n'.join(values)

    return file_record.get('description') or file_record.get('name') or ''


def _user_by_id(data: dict[str, Any], user_id: str | None) -> dict[str, Any]:
    user = next((item for item in data['users'] if item['id'] == (user_id or 'user-intern')), None)
    if not user:
        raise HTTPException(status_code=404, detail='User not found')
    return user


def _user_by_name(data: dict[str, Any], name: str) -> dict[str, Any] | None:
    return next((item for item in data['users'] if item.get('name') == name), None)


def _is_admin(user: dict[str, Any]) -> bool:
    return user.get('role') in {'super_admin', 'hr_admin', 'it_admin'}


def _can_see(file_record: dict[str, Any], user: dict[str, Any]) -> bool:
    if _is_admin(user):
        return True
    if file_record.get('access') == 'company':
        return True
    if file_record.get('ownerId') == user['id']:
        return True
    if user['id'] in file_record.get('sharedWithIds', []):
        return True
    if user['name'] in file_record.get('sharedWith', []):
        return True
    return False


def _public_record(file_record: dict[str, Any]) -> dict[str, Any]:
    public = {key: value for key, value in file_record.items() if key != 'storedName'}
    file_id = public['id']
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
        if folder.get('scope') == 'common' or folder.get('ownerId') in {None, user['id']} or _is_admin(user):
            visible_folders.append(folder)
    return [KnowledgeFolder(**folder) for folder in visible_folders]


def create_folder(payload: FolderCreate, user_id: str = 'user-intern') -> KnowledgeFolder:
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail='Folder name is required')

    data = _read_storage()
    user = _user_by_id(data, user_id)
    if payload.scope == 'common' and not _is_admin(user):
        raise HTTPException(status_code=403, detail='Only admins can create company folders')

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
    if folder.get('ownerId') not in {None, user['id']} and not _is_admin(user):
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
    return [KnowledgeFile(**_public_record(file_record)) for file_record in visible]


def get_file(file_id: str, user_id: str = 'user-intern') -> KnowledgeFile:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    file_record = next((item for item in data['files'] if item['id'] == file_id), None)
    if not file_record:
        raise HTTPException(status_code=404, detail='File not found')
    if not _can_see(file_record, user):
        raise HTTPException(status_code=403, detail='No access to this file')
    return KnowledgeFile(**_public_record(file_record))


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
        scope = current_settings.scope or 'personal'
        if scope == 'common' and not _is_admin(user):
            scope = 'personal'
        folder_id = current_settings.folderId or _default_folder(scope)
        access: AccessLevel = current_settings.access
        shared_with_ids = list(current_settings.sharedWithIds)
        shared_with_names = list(current_settings.sharedWith)

        # Фронт пока оперирует именами коллег. Backend дополнительно резолвит id, чтобы уведомления были нормальными.
        if access == 'shared':
            for name in list(shared_with_names):
                colleague = _user_by_name(data, name)
                if colleague and colleague['id'] not in shared_with_ids:
                    shared_with_ids.append(colleague['id'])
            for shared_user_id in list(shared_with_ids):
                colleague = _user_by_id(data, shared_user_id)
                if colleague['name'] not in shared_with_names:
                    shared_with_names.append(colleague['name'])
        else:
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
            'description': 'Файл загружен через backend API и сохранён на сервере.',
            'tags': ['backend', 'upload'],
            'isSeed': False,
            'storageMode': 'server',
            'storedName': stored_name,
        }
        created.append(file_record)
        _create_share_notifications(data, file_record, user)

    data['files'] = created + data['files']
    try:
        from app.services import rag

        for item in created:
            rag.index_file(item, data)
    except Exception:
        # Upload should not fail only because the optional RAG indexer is not configured or temporarily unavailable.
        pass
    _write_storage(data)
    return [KnowledgeFile(**_public_record(item)) for item in created]


def _create_share_notifications(data: dict[str, Any], file_record: dict[str, Any], owner: dict[str, Any]) -> None:
    recipients: list[str] = []
    if file_record.get('access') == 'company':
        recipients = [user['id'] for user in data['users'] if user['id'] != owner['id']]
    elif file_record.get('access') == 'shared':
        recipients = [user_id for user_id in file_record.get('sharedWithIds', []) if user_id != owner['id']]

    for user_id in recipients:
        data['notifications'].insert(0, {
            'id': f'notice-{uuid4()}',
            'userId': user_id,
            'type': 'file_shared',
            'title': 'Новый документ доступен',
            'text': f'{owner["name"]} предоставил доступ к файлу «{file_record["name"]}».',
            'fileId': file_record['id'],
            'createdAt': now_iso(),
            'isRead': False,
        })


def delete_file(file_id: str, user_id: str = 'user-intern') -> None:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    file_record = next((item for item in data['files'] if item['id'] == file_id), None)
    if not file_record:
        raise HTTPException(status_code=404, detail='File not found')
    if file_record.get('ownerId') != user['id'] and not _is_admin(user):
        raise HTTPException(status_code=403, detail='No access to delete this file')

    path = UPLOADS_DIR / file_record.get('storedName', '')
    if path.exists():
        path.unlink()

    data['files'] = [item for item in data['files'] if item['id'] != file_id]
    data['ragChunks'] = [chunk for chunk in data.get('ragChunks', []) if chunk.get('fileId') != file_id]
    _write_storage(data)


def update_permissions(file_id: str, access: AccessLevel, shared_with: list[str], shared_with_ids: list[str] | None = None, user_id: str = 'user-intern') -> KnowledgeFile:
    data = _read_storage()
    user = _user_by_id(data, user_id)
    file_record = next((item for item in data['files'] if item['id'] == file_id), None)
    if not file_record:
        raise HTTPException(status_code=404, detail='File not found')
    if file_record.get('ownerId') != user['id'] and not _is_admin(user):
        raise HTTPException(status_code=403, detail='No access to update permissions')

    resolved_ids = list(shared_with_ids or [])
    resolved_names = list(shared_with)
    if access == 'shared':
        for name in list(resolved_names):
            colleague = _user_by_name(data, name)
            if colleague and colleague['id'] not in resolved_ids:
                resolved_ids.append(colleague['id'])
        for colleague_id in list(resolved_ids):
            colleague = _user_by_id(data, colleague_id)
            if colleague['name'] not in resolved_names:
                resolved_names.append(colleague['name'])
    else:
        resolved_ids = []
        resolved_names = []

    file_record['access'] = access
    file_record['sharedWith'] = resolved_names
    file_record['sharedWithIds'] = resolved_ids
    _create_share_notifications(data, file_record, user)
    _write_storage(data)
    return KnowledgeFile(**_public_record(file_record))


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
            value = value_node.text if value_node is not None else ''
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
