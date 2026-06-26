# OnboardAI Frontend Skeleton

Кликабельный Vue/Vite MVP корпоративного AI-ассистента для летней практики.

## Что есть в текущей версии

- Моковая авторизация.
- Быстрый переключатель сверху: **База знаний / AI-чат**.
- Левая навигация остаётся как карта разделов, но основной переход теперь рядом с шапкой.
- Общая база знаний и отдельный раздел **Личные файлы**.
- Папки для HR, IT, договоров, финансов, личных документов и заметок.
- Переключение отображения файлов: **список / сетка**.
- Распознавание форматов PDF, Word, Excel, PowerPoint, TXT, MD, CSV, изображений и архивов.
- Встроенный просмотр:
  - PDF через браузерный iframe;
  - TXT/MD через iframe;
  - DOCX/XLSX через подготовленные HTML-превью;
  - изображения через `<img>`.
- Права доступа к файлам:
  - только я;
  - доступ по списку;
  - вся компания.
- Условная кнопка «Поделиться» и список коллег.
- Локальный cache через `localStorage` для прав доступа и небольших пользовательских загрузок.
- 17 демонстрационных деловых файлов в `public/sample-files`.

## Запуск

```bash
npm install
npm run dev
```

Открыть:

```txt
http://localhost:5173
```

## Где лежат моковые документы

```txt
public/sample-files/
public/previews/
```

Файлы в `sample-files` — реальные демонстрационные PDF/DOCX/XLSX/TXT/MD.  
HTML-превью в `previews` используются для просмотра Word/Excel внутри сайта без backend-конвертера.

## Где менять моковые данные

```txt
src/shared/api/mockApi.ts
```

## Где логика файлов

```txt
src/shared/stores/files.store.ts
src/shared/utils/fileTypes.ts
```

## Будущий backend-контракт

Пока API нет, слой сделан под будущую замену моков на реальные запросы FastAPI:

```txt
GET    /api/files
POST   /api/files
GET    /api/files/:id
PATCH  /api/files/:id/access
DELETE /api/files/:id
POST   /api/chat
WS     /ws/voice
```


## v3 changes

- Removed duplicate top navigation switch; navigation remains in the left sidebar.
- Stabilized list/grid switching in the knowledge base layout.
- Company-wide file access hides the colleague sharing list.
