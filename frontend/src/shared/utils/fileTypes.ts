import type { FileKind } from '@/shared/types'

type FileTypeMeta = {
  kind: FileKind
  label: string
  icon: string
  preview: string
  mimeType: string
}

const extensionMap: Record<string, FileTypeMeta> = {
  pdf: { kind: 'pdf', label: 'PDF-документ', icon: 'PDF', preview: 'Можно открыть во встроенном PDF-просмотре браузера', mimeType: 'application/pdf' },
  doc: { kind: 'word', label: 'Word-документ', icon: 'DOC', preview: 'Для Word показываем HTML-превью, исходник можно скачать или открыть отдельно', mimeType: 'application/msword' },
  docx: { kind: 'word', label: 'Word-документ', icon: 'DOCX', preview: 'Для Word показываем HTML-превью, исходник можно скачать или открыть отдельно', mimeType: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' },
  xls: { kind: 'excel', label: 'Excel-таблица', icon: 'XLS', preview: 'Для таблиц показываем HTML-превью, исходник можно скачать или открыть отдельно', mimeType: 'application/vnd.ms-excel' },
  xlsx: { kind: 'excel', label: 'Excel-таблица', icon: 'XLSX', preview: 'Для таблиц показываем HTML-превью, исходник можно скачать или открыть отдельно', mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' },
  ppt: { kind: 'powerpoint', label: 'PowerPoint-презентация', icon: 'PPT', preview: 'Презентации пока отображаются как карточка файла', mimeType: 'application/vnd.ms-powerpoint' },
  pptx: { kind: 'powerpoint', label: 'PowerPoint-презентация', icon: 'PPTX', preview: 'Презентации пока отображаются как карточка файла', mimeType: 'application/vnd.openxmlformats-officedocument.presentationml.presentation' },
  txt: { kind: 'text', label: 'Текстовый документ', icon: 'TXT', preview: 'Можно показать текстовое содержимое в браузере', mimeType: 'text/plain' },
  md: { kind: 'text', label: 'Markdown-документ', icon: 'MD', preview: 'Можно показать текстовое содержимое в браузере', mimeType: 'text/markdown' },
  csv: { kind: 'text', label: 'CSV-таблица', icon: 'CSV', preview: 'Можно показать как текст или таблицу', mimeType: 'text/csv' },
  png: { kind: 'image', label: 'Изображение', icon: 'IMG', preview: 'Можно открыть как изображение', mimeType: 'image/png' },
  jpg: { kind: 'image', label: 'Изображение', icon: 'IMG', preview: 'Можно открыть как изображение', mimeType: 'image/jpeg' },
  jpeg: { kind: 'image', label: 'Изображение', icon: 'IMG', preview: 'Можно открыть как изображение', mimeType: 'image/jpeg' },
  zip: { kind: 'archive', label: 'Архив', icon: 'ZIP', preview: 'Архив можно загрузить, но индексировать лучше отдельные документы', mimeType: 'application/zip' },
}

const defaultMeta: FileTypeMeta = {
  kind: 'unknown',
  label: 'Неизвестный формат',
  icon: 'FILE',
  preview: 'Для этого формата пока нет режима просмотра',
  mimeType: 'application/octet-stream',
}

export function getExtension(fileName: string): string {
  const parts = fileName.toLowerCase().split('.')
  return parts.length > 1 ? parts.pop() ?? '' : ''
}

export function detectFileType(fileName: string, mimeType = ''): FileTypeMeta & { extension: string } {
  const extension = getExtension(fileName)

  if (extension && extensionMap[extension]) {
    return { ...extensionMap[extension], extension }
  }

  if (mimeType.includes('pdf')) return { ...extensionMap.pdf, extension: 'pdf' }
  if (mimeType.includes('word')) return { ...extensionMap.docx, extension: 'docx' }
  if (mimeType.includes('excel') || mimeType.includes('spreadsheet')) return { ...extensionMap.xlsx, extension: 'xlsx' }
  if (mimeType.includes('presentation') || mimeType.includes('powerpoint')) return { ...extensionMap.pptx, extension: 'pptx' }
  if (mimeType.includes('text')) return { ...extensionMap.txt, extension: extension || 'txt' }
  if (mimeType.includes('image')) return { ...extensionMap.png, extension: extension || 'png' }

  return { ...defaultMeta, extension: extension || 'unknown' }
}

export function isBusinessDocument(kind: FileKind): boolean {
  return ['pdf', 'word', 'excel', 'powerpoint', 'text'].includes(kind)
}
