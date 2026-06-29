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

## Команды сборки и перезапуска

Первый запуск backend:

```powershell
cd C:\Bars
copy .env.example .env
docker compose up --build
```

Пересобрать backend после изменения зависимостей или Dockerfile:

```powershell
docker compose build --no-cache backend
docker compose up
```

Перезапустить backend после изменения `.env`:

```powershell
docker compose up --build
```

Скачать локальную embedding-модель заранее:

```powershell
docker compose exec backend uv run python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', device='cpu')"
```

Сборка frontend:

```powershell
cd C:\Bars\frontend
npm install
npm run build
```

Запуск frontend в dev-режиме:

```powershell
npm run dev
```

## Настройка AI через Freemodel

Backend использует OpenAI-compatible API. Для Freemodel укажите в `.env`:

```env
OPENAI_COMPATIBLE_BASE_URL=https://api.freemodel.dev/v1
OPENAI_COMPATIBLE_API_KEY=YOUR_API_KEY
OPENAI_COMPATIBLE_CHAT_MODEL=MODEL_ID
LOCAL_EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
RAG_MIN_RELEVANCE_SCORE=0.4
RAG_MIN_KEYWORD_OVERLAP=1
```

Получить список доступных моделей:

```powershell
curl.exe https://api.freemodel.dev/v1/models `
  -H "Authorization: Bearer YOUR_API_KEY"
```

Если ключ не нужен:

```powershell
curl.exe https://api.freemodel.dev/v1/models
```

Проверить выбранную модель напрямую:

```powershell
curl.exe https://api.freemodel.dev/v1/chat/completions `
  -H "Content-Type: application/json" `
  -H "Authorization: Bearer YOUR_API_KEY" `
  -d "{\"model\":\"MODEL_ID\",\"messages\":[{\"role\":\"user\",\"content\":\"Привет. Ответь одним предложением.\"}]}"
```

После выбора модели перезапустите backend:

```powershell
docker compose up --build
```

Первый RAG-запрос может занять дольше обычного: backend скачивает локальную embedding-модель для поиска по документам. Чтобы скачать её заранее:

```powershell
docker compose exec backend uv run python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2', device='cpu')"
```

Если локальная embedding-модель не запустится, backend останется рабочим и временно вернётся к поиску по метаданным. Для более строгой отсечки нерелевантных фрагментов увеличьте `RAG_MIN_RELEVANCE_SCORE`, например до `0.45`.

## Как работает RAG

RAG используется в эндпоинте `POST /api/chat`:

1. Backend берёт только документы, доступные текущему пользователю.
2. Текст документов режется на фрагменты.
3. Для фрагментов строятся локальные embeddings через `sentence-transformers`.
4. Вопрос пользователя тоже превращается в embedding.
5. Backend выбирает фрагменты по cosine similarity.
6. Дополнительно отбрасываются фрагменты без пересечения по ключевым словам вопроса.
7. Если релевантного контекста нет, LLM не вызывается.
8. Если контекст найден, он отправляется во внешнюю OpenAI-compatible LLM только для формулировки ответа.

Основные настройки RAG в `.env`:

```env
LOCAL_EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
RAG_MIN_RELEVANCE_SCORE=0.4
RAG_MIN_KEYWORD_OVERLAP=1
```

Если ассистент отвечает не по делу:

- увеличьте `RAG_MIN_RELEVANCE_SCORE` до `0.45` или `0.5`;
- проверьте, что `OPENAI_COMPATIBLE_BASE_URL` заканчивается на `/v1`;
- перезапустите backend после изменения `.env`;
- задавайте вопрос словами, которые реально встречаются в документе.

После смены embedding-модели старые чанки будут переиндексированы при следующем обращении к чату или загрузке файла.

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
