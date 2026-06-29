# Bars / OnboardAI — fullstack MVP

В этой сборке фронтенд и бэкенд собраны в одном проекте, чтобы можно было локально проверить связку без полноценной корпоративной инфраструктуры.

## Что внутри

```txt
backend/   FastAPI API, хранение файлов, роли, сотрудники, папки, доступы
frontend/  Vue 3 + Vite интерфейс OnboardAI
```

## Запуск backend

```powershell
cd C:\Bars
copy .env.example .env
docker compose up --build
```

Backend будет доступен здесь:

```txt
http://localhost:8000
http://localhost:8000/docs
```

## Запуск frontend

В новом PowerShell:

```powershell
cd C:\Bars\frontend
npm install
npm run dev
```

Frontend:

```txt
http://localhost:5173
```

## Демо-аккаунты

В окне входа будут доступны сотрудники из разных отделов:

| Аккаунт | Роль | Отдел |
|---|---|---|
| Алексей Громов | Суперадминистратор | Руководство |
| Марина Волкова | HR-администратор | HR |
| Даниил Козлов | IT-администратор | IT |
| Ирина Соколова | Юрист | Юридический отдел |
| Павел Смирнов | Финансист | Финансы |
| Антон Орлов | Руководитель | Продуктовая команда |
| Семён Лубенец | Стажёр | Продуктовая команда |

## Реализованные API

```txt
GET    /api/health

GET    /api/auth/users
POST   /api/auth/login
GET    /api/auth/me

GET    /api/files
POST   /api/files/upload
GET    /api/files/{file_id}
GET    /api/files/{file_id}/download
GET    /api/files/{file_id}/preview
DELETE /api/files/{file_id}
PATCH  /api/files/{file_id}/permissions
POST   /api/files/{file_id}/share

GET    /api/folders
POST   /api/folders
DELETE /api/folders/{folder_id}

GET    /api/notifications
PATCH  /api/notifications/{notification_id}/read

POST   /api/chat
GET    /api/meta/schema
```

## Как сейчас хранятся данные

Для быстрого MVP без долгой настройки БД:

```txt
backend/storage/uploads/       оригинальные загруженные файлы
backend/storage/storage.json   пользователи, роли, папки, файлы, доступы, уведомления
```

При этом в backend уже заложены SQLAlchemy-модели и Alembic-миграция под будущие таблицы PostgreSQL:

```txt
departments
roles
users
folders
documents
document_access
notifications
chat_messages
```

То есть сейчас можно быстро тестировать продукт, а потом перенести storage.json на реальные таблицы.

## Права доступа

У документа есть уровень доступа:

```txt
private — видит только владелец и администраторы;
shared  — видит владелец, администраторы и выбранные сотрудники;
company — видят все сотрудники компании.
```

При загрузке через UI можно настроить доступ отдельно для каждого файла. Если файл расшарен по списку или на всю компанию, backend создаёт уведомления для получателей.

## Что проверять

1. Войти разными демо-аккаунтами.
2. Загрузить файлы через кнопку или drag&drop.
3. Для одного файла оставить `Только я`, для другого выбрать `По списку`, для третьего — `Компания`.
4. Перезайти под другим сотрудником и проверить видимость файлов.
5. Открыть предпросмотр, развернуть просмотр, скачать оригинал.
6. Создать и удалить папку.
7. Задать вопрос в AI-чате: сейчас это простой поиск по метаданным доступных документов, далее сюда подключается RAG.

## Следующие шаги

- Перенести JSON-хранилище на PostgreSQL-таблицы.
- Добавить нормальную JWT/OAuth/SSO-авторизацию.
- Подключить извлечение текста из PDF/DOCX/XLSX.
- Добавить эмбеддинги и pgvector для RAG-поиска.
- Подключить WebSocket/voice pipeline.
