# Backend storage

MVP-хранилище до полноценной PostgreSQL-интеграции.

```txt
uploads/        оригинальные загруженные файлы
storage.json    метаданные, сотрудники, роли, папки, доступы, уведомления
rag_index.json  чанки документов и embeddings для RAG
extracted_text/ извлечённый текст документов
```

Файлы `storage.json`, `rag_index.json` и папка `extracted_text/` создаются автоматически при первом запуске backend и загрузке документов.
