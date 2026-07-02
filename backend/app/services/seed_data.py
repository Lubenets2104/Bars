from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

NOW = lambda: datetime.now(UTC).isoformat()

DEPARTMENTS: list[dict[str, Any]] = [
    {'id': 'dep-management', 'name': 'Руководство', 'code': 'MNG'},
    {'id': 'dep-hr', 'name': 'HR', 'code': 'HR'},
    {'id': 'dep-it', 'name': 'IT', 'code': 'IT'},
    {'id': 'dep-legal', 'name': 'Юридический отдел', 'code': 'LEG'},
    {'id': 'dep-finance', 'name': 'Финансы', 'code': 'FIN'},
    {'id': 'dep-product', 'name': 'Продуктовая команда', 'code': 'PRD'},
]

ROLES: list[dict[str, Any]] = [
    {
        'id': 'role-super-admin',
        'code': 'super_admin',
        'name': 'Суперадминистратор',
        'description': 'Полный доступ к базе знаний, личным файлам, пользователям и настройкам.',
        'permissions': ['files:read_all', 'files:write_all', 'folders:write_all', 'users:read', 'notifications:read_all'],
    },
    {
        'id': 'role-hr-admin',
        'code': 'hr_admin',
        'name': 'HR-администратор',
        'description': 'Ведение HR-регламентов, материалов адаптации и онбординга.',
        'permissions': ['files:read_company', 'files:write_company', 'folders:write_company', 'users:read'],
    },
    {
        'id': 'role-it-admin',
        'code': 'it_admin',
        'name': 'IT-администратор',
        'description': 'Ведение IT-инструкций, доступов, VPN, оборудования и сервисных регламентов.',
        'permissions': ['files:read_company', 'files:write_company', 'folders:write_company'],
    },
    {
        'id': 'role-manager',
        'code': 'manager',
        'name': 'Руководитель',
        'description': 'Доступ к общей базе знаний и файлам, которыми поделились сотрудники.',
        'permissions': ['files:read_company', 'files:share_own', 'folders:write_own'],
    },
    {
        'id': 'role-employee',
        'code': 'employee',
        'name': 'Сотрудник',
        'description': 'Базовый доступ к общей базе знаний и личным документам.',
        'permissions': ['files:read_company', 'files:share_own', 'folders:write_own'],
    },
    {
        'id': 'role-intern',
        'code': 'intern',
        'name': 'Стажёр',
        'description': 'Ограниченный доступ: общая база знаний, личные файлы и документы по списку.',
        'permissions': ['files:read_company', 'files:share_own', 'folders:write_own'],
    },
]

USERS: list[dict[str, Any]] = [
    {
        'id': 'user-super-admin',
        'name': 'Алексей Громов',
        'email': 'alexey.gromov@bars.local',
        'role': 'super_admin',
        'roleLabel': 'Суперадминистратор',
        'department': 'Руководство',
        'departmentId': 'dep-management',
        'position': 'Операционный директор',
        'isActive': True,
    },
    {
        'id': 'user-hr',
        'name': 'Марина Волкова',
        'email': 'marina.volkova@bars.local',
        'role': 'hr_admin',
        'roleLabel': 'HR-администратор',
        'department': 'HR',
        'departmentId': 'dep-hr',
        'position': 'HR-партнёр',
        'isActive': True,
    },
    {
        'id': 'user-it',
        'name': 'Даниил Козлов',
        'email': 'daniil.kozlov@bars.local',
        'role': 'it_admin',
        'roleLabel': 'IT-администратор',
        'department': 'IT',
        'departmentId': 'dep-it',
        'position': 'Системный администратор',
        'isActive': True,
    },
    {
        'id': 'user-legal',
        'name': 'Ирина Соколова',
        'email': 'irina.sokolova@bars.local',
        'role': 'employee',
        'roleLabel': 'Юрист',
        'department': 'Юридический отдел',
        'departmentId': 'dep-legal',
        'position': 'Юрисконсульт',
        'isActive': True,
    },
    {
        'id': 'user-finance',
        'name': 'Павел Смирнов',
        'email': 'pavel.smirnov@bars.local',
        'role': 'employee',
        'roleLabel': 'Финансист',
        'department': 'Финансы',
        'departmentId': 'dep-finance',
        'position': 'Финансовый аналитик',
        'isActive': True,
    },
    {
        'id': 'user-manager',
        'name': 'Антон Орлов',
        'email': 'anton.orlov@bars.local',
        'role': 'manager',
        'roleLabel': 'Руководитель',
        'department': 'Продуктовая команда',
        'departmentId': 'dep-product',
        'position': 'Руководитель команды',
        'isActive': True,
    },
    {
        'id': 'user-intern',
        'name': 'Семён Лубенец',
        'email': 'semen.lubenets@bars.local',
        'role': 'intern',
        'roleLabel': 'Стажёр',
        'department': 'Продуктовая команда',
        'departmentId': 'dep-product',
        'position': 'Фронтенд-стажёр',
        'isActive': True,
    },
]

DEFAULT_FOLDERS: list[dict[str, Any]] = [
    {'id': 'kb-hr', 'name': 'HR и онбординг', 'parentId': None, 'scope': 'common', 'ownerId': 'user-hr', 'isSeed': True},
    {'id': 'kb-it', 'name': 'IT-регламенты', 'parentId': None, 'scope': 'common', 'ownerId': 'user-it', 'isSeed': True},
    {'id': 'kb-legal', 'name': 'Договоры и шаблоны', 'parentId': None, 'scope': 'common', 'ownerId': 'user-legal', 'isSeed': True},
    {'id': 'kb-finance', 'name': 'Финансы', 'parentId': None, 'scope': 'common', 'ownerId': 'user-finance', 'isSeed': True},
    {'id': 'my-docs', 'name': 'Мои документы', 'parentId': None, 'scope': 'personal', 'ownerId': None, 'isSeed': True},
    {'id': 'my-notes', 'name': 'Заметки и черновики', 'parentId': None, 'scope': 'personal', 'ownerId': None, 'isSeed': True},
    {'id': 'shared-inbox', 'name': 'Входящие от коллег', 'parentId': None, 'scope': 'shared', 'ownerId': None, 'isSeed': True},
]

SCHEMA_DESCRIPTION: list[dict[str, str]] = [
    {'table': 'departments', 'purpose': 'Отделы компании: HR, IT, Legal, Finance, Product, Management.'},
    {'table': 'roles', 'purpose': 'Роли и наборы прав: super_admin, hr_admin, it_admin, manager, employee, intern.'},
    {'table': 'users', 'purpose': 'Демо-аккаунты сотрудников для входа без пароля на этапе MVP.'},
    {'table': 'folders', 'purpose': 'Папки общей базы знаний, личного пространства и входящих документов от коллег.'},
    {'table': 'files', 'purpose': 'Метаданные документов. Оригиналы лежат на диске в storage/uploads.'},
    {'table': 'file_access', 'purpose': 'Логическая модель доступа: owner, private/shared/company, список пользователей.'},
    {'table': 'notifications', 'purpose': 'Уведомления сотрудникам о новых расшаренных документах.'},
    {'table': 'chat_messages', 'purpose': 'История вопросов к ассистенту и найденные источники.'},
    {'table': 'document_chunks', 'purpose': 'Чанки документов и embeddings для RAG-поиска через pgvector.'},
]

