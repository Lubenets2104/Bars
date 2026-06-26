import type { FileKind } from '@/shared/types'

type FileTypeMeta = {
  kind: FileKind
  label: string
  icon: string
  preview: string
}

const extensionMap: Record<string, FileTypeMeta> = {
  pdf: { kind: 'pdf', label: 'PDF-документ', icon: 'PDF', preview: 'Можно открыть во встроенном просмотре' },
  doc: { kind: 'word', label: 'Word-документ', icon: 'DOC', preview: 'Предпросмотр Word появится после интеграции backend' },
  docx: { kind: 'word', label: 'Word-документ', icon: 'DOCX', preview: 'Предпросмотр Word появится после интеграции backend' },
  xls: { kind: 'excel', label: 'Excel-таблица', icon: 'XLS', preview: 'Предпросмотр таблиц появится после интеграции backend' },
  xlsx: { kind: 'excel', label: 'Excel-таблица', icon: 'XLSX', preview: 'Предпросмотр таблиц появится после интеграции backend' },
  ppt: { kind: 'powerpoint', label: 'PowerPoint-презентация', icon: 'PPT', preview: 'Предпросмотр презентаций появится после интеграции backend' },
  pptx: { kind: 'powerpoint', label: 'PowerPoint-презентация', icon: 'PPTX', preview: 'Предпросмотр презентаций появится после интеграции backend' },
  txt: { kind: 'text', label: 'Текстовый документ', icon: 'TXT', preview: 'Можно показать текстовое содержимое' },
  md: { kind: 'text', label: 'Markdown-документ', icon: 'MD', preview: 'Можно показать текстовое содержимое' },
  csv: { kind: 'text', label: 'CSV-таблица', icon: 'CSV', preview: 'Можно показать как текст или таблицу' },
  png: { kind: 'image', label: 'Изображение', icon: 'IMG', preview: 'Можно открыть как изображение' },
  jpg: { kind: 'image', label: 'Изображение', icon: 'IMG', preview: 'Можно открыть как изображение' },
  jpeg: { kind: 'image', label: 'Изображение', icon: 'IMG', preview: 'Можно открыть как изображение' },
  zip: { kind: 'archive', label: 'Архив', icon: 'ZIP', preview: 'Архив можно загрузить, но индексировать лучше отдельные документы' },
}

const defaultMeta: FileTypeMeta = {
  kind: 'unknown',
  label: 'Неизвестный формат',
  icon: 'FILE',
  preview: 'Для этого формата пока нет режима просмотра',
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
  if (mimeType.includes('text')) return { ...extensionMap.txt, extension: 'txt' }
  if (mimeType.includes('image')) return { ...extensionMap.png, extension: 'png' }

  return { ...defaultMeta, extension: extension || 'unknown' }
}

export function isBusinessDocument(kind: FileKind): boolean {
  return ['pdf', 'word', 'excel', 'powerpoint', 'text'].includes(kind)
}
