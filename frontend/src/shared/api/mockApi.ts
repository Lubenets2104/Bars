import type { ChatMessage, KnowledgeFile, KnowledgeFolder } from '@/shared/types'

const now = new Date()

export const mockFolders: KnowledgeFolder[] = [
  { id: 'root', name: 'База знаний', parentId: null },
  { id: 'hr', name: 'HR и онбординг', parentId: 'root' },
  { id: 'it', name: 'IT-регламенты', parentId: 'root' },
  { id: 'legal', name: 'Договоры и шаблоны', parentId: 'root' },
  { id: 'finance', name: 'Финансы', parentId: 'root' },
]

export const mockFiles: KnowledgeFile[] = [
  {
    id: 'file-1',
    name: 'Регламент_оформления_отпуска.pdf',
    kind: 'pdf',
    extension: 'pdf',
    mimeType: 'application/pdf',
    size: 1489000,
    uploadedAt: new Date(now.getTime() - 1000 * 60 * 90).toISOString(),
    status: 'ready',
    folderId: 'hr',
    description: 'Порядок подачи заявления, сроки согласования, контакты HR.',
  },
  {
    id: 'file-2',
    name: 'Welcome_pack_нового_сотрудника.docx',
    kind: 'word',
    extension: 'docx',
    mimeType: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    size: 932000,
    uploadedAt: new Date(now.getTime() - 1000 * 60 * 240).toISOString(),
    status: 'processing',
    folderId: 'hr',
    description: 'Памятка для новичка: первые шаги, доступы, полезные ссылки.',
  },
  {
    id: 'file-3',
    name: 'Инструкция_Wi-Fi_и_VPN.pdf',
    kind: 'pdf',
    extension: 'pdf',
    mimeType: 'application/pdf',
    size: 622000,
    uploadedAt: new Date(now.getTime() - 1000 * 60 * 20).toISOString(),
    status: 'ready',
    folderId: 'it',
    description: 'Подключение к корпоративной сети и удалённому доступу.',
  },
  {
    id: 'file-4',
    name: 'Шаблон_служебной_записки.docx',
    kind: 'word',
    extension: 'docx',
    mimeType: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    size: 110000,
    uploadedAt: new Date(now.getTime() - 1000 * 60 * 60 * 22).toISOString(),
    status: 'ready',
    folderId: 'legal',
    description: 'Унифицированный шаблон внутренней служебной записки.',
  },
  {
    id: 'file-5',
    name: 'Заявка_на_оборудование.xlsx',
    kind: 'excel',
    extension: 'xlsx',
    mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    size: 264000,
    uploadedAt: new Date(now.getTime() - 1000 * 60 * 60 * 42).toISOString(),
    status: 'error',
    folderId: 'finance',
    description: 'Форма для заказа оборудования и расходных материалов.',
  },
]

export const mockMessages: ChatMessage[] = [
  {
    id: 'msg-1',
    role: 'assistant',
    text: 'Привет! Я корпоративный AI-ассистент. Могу помочь найти регламент, объяснить процесс или подсказать, какой документ открыть.',
    createdAt: new Date(now.getTime() - 1000 * 60 * 6).toISOString(),
  },
  {
    id: 'msg-2',
    role: 'user',
    text: 'Как оформить отпуск?',
    createdAt: new Date(now.getTime() - 1000 * 60 * 5).toISOString(),
  },
  {
    id: 'msg-3',
    role: 'assistant',
    text: 'По базе знаний найден регламент оформления отпуска. Коротко: заявление нужно подать заранее, согласовать с руководителем и отправить в HR. Точные сроки лучше сверить в документе.',
    createdAt: new Date(now.getTime() - 1000 * 60 * 4).toISOString(),
    sources: [],
  },
]

export const mockApi = {
  async getFolders() {
    return mockFolders
  },

  async getFiles() {
    return mockFiles
  },

  async getMessages() {
    return mockMessages
  },
}
