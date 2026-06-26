import type { ChatMessage, Colleague, KnowledgeFile, KnowledgeFolder } from '@/shared/types'
import { detectFileType } from '@/shared/utils/fileTypes'

const now = new Date()
const minutesAgo = (minutes: number) => new Date(now.getTime() - 1000 * 60 * minutes).toISOString()
const fileUrl = (name: string) => `/sample-files/${name}`
const previewUrl = (id: string) => `/previews/${id}.html`

export const mockColleagues: Colleague[] = [
  { id: 'user-anna', name: 'Анна Морозова', role: 'HR-координатор', department: 'HR' },
  { id: 'user-ivan', name: 'Иван Петров', role: 'Backend Intern', department: 'IT' },
  { id: 'user-maria', name: 'Мария Ким', role: 'QA / аналитик', department: 'QA' },
  { id: 'user-oleg', name: 'Олег Смирнов', role: 'TechLead', department: 'R&D' },
]

export const mockFolders: KnowledgeFolder[] = [
  { id: 'hr', name: 'HR и онбординг', parentId: null, scope: 'common' },
  { id: 'it', name: 'IT-регламенты', parentId: null, scope: 'common' },
  { id: 'legal', name: 'Договоры и шаблоны', parentId: null, scope: 'common' },
  { id: 'finance', name: 'Финансы', parentId: null, scope: 'common' },
  { id: 'my-docs', name: 'Мои документы', parentId: null, scope: 'personal' },
  { id: 'my-notes', name: 'Заметки и черновики', parentId: null, scope: 'personal' },
]

type SeedFileInput = {
  id: string
  name: string
  size: number
  uploadedAgo: number
  status: KnowledgeFile['status']
  folderId: string
  scope: KnowledgeFile['scope']
  owner: string
  access: KnowledgeFile['access']
  sharedWith?: string[]
  description: string
  tags?: string[]
  sourceName?: string
}

function makeFile(input: SeedFileInput): KnowledgeFile {
  const detected = detectFileType(input.name)

  return {
    id: input.id,
    name: input.name,
    kind: detected.kind,
    extension: detected.extension,
    mimeType: detected.mimeType,
    size: input.size,
    uploadedAt: minutesAgo(input.uploadedAgo),
    status: input.status,
    folderId: input.folderId,
    scope: input.scope,
    owner: input.owner,
    access: input.access,
    sharedWith: input.sharedWith ?? [],
    url: fileUrl(input.sourceName ?? input.name),
    previewUrl: previewUrl(input.id),
    description: input.description,
    tags: input.tags ?? [],
    isSeed: true,
    storageMode: 'seed',
  }
}

export const mockFiles: KnowledgeFile[] = [
  makeFile({
    id: 'file-1',
    name: 'Регламент_оформления_отпуска.pdf',
    sourceName: 'vacation-policy.pdf',
    size: 49133,
    uploadedAgo: 90,
    status: 'ready',
    folderId: 'hr',
    scope: 'common',
    owner: 'HR-отдел',
    access: 'company',
    description: 'Порядок подачи заявления, сроки согласования, контакты HR.',
    tags: ['отпуск', 'HR', 'регламент'],
  }),
  makeFile({
    id: 'file-2',
    name: 'Welcome_pack_нового_сотрудника.docx',
    sourceName: 'welcome-pack.docx',
    size: 38234,
    uploadedAgo: 240,
    status: 'processing',
    folderId: 'hr',
    scope: 'common',
    owner: 'HR-отдел',
    access: 'company',
    description: 'Памятка для новичка: первые шаги, доступы, полезные ссылки.',
    tags: ['онбординг', 'памятка'],
  }),
  makeFile({
    id: 'file-3',
    name: 'Политика_адаптации_90_дней.docx',
    sourceName: 'adaptation-90-days.docx',
    size: 38217,
    uploadedAgo: 510,
    status: 'ready',
    folderId: 'hr',
    scope: 'common',
    owner: 'HR-отдел',
    access: 'company',
    description: 'Контрольные точки адаптации, роли HR, наставника и руководителя.',
    tags: ['адаптация', '90 дней'],
  }),
  makeFile({
    id: 'file-4',
    name: 'Инструкция_Wi-Fi_и_VPN.pdf',
    sourceName: 'wifi-vpn-guide.pdf',
    size: 48091,
    uploadedAgo: 20,
    status: 'ready',
    folderId: 'it',
    scope: 'common',
    owner: 'IT Service Desk',
    access: 'company',
    description: 'Подключение к корпоративной сети и удалённому доступу.',
    tags: ['VPN', 'Wi-Fi', 'доступы'],
  }),
  makeFile({
    id: 'file-5',
    name: 'Регламент_выдачи_доступов.pdf',
    sourceName: 'access-management-policy.pdf',
    size: 48267,
    uploadedAgo: 1440,
    status: 'ready',
    folderId: 'it',
    scope: 'common',
    owner: 'IT Service Desk',
    access: 'company',
    description: 'Роли, уровни доступа и порядок согласования прав.',
    tags: ['доступы', 'SLA'],
  }),
  makeFile({
    id: 'file-6',
    name: 'Чеклист_настройки_рабочего_места.txt',
    sourceName: 'workplace-checklist.txt',
    size: 345,
    uploadedAgo: 76,
    status: 'ready',
    folderId: 'it',
    scope: 'common',
    owner: 'IT Service Desk',
    access: 'company',
    description: 'Короткий чеклист установки ПО и проверки доступов.',
    tags: ['чеклист', 'рабочее место'],
  }),
  makeFile({
    id: 'file-7',
    name: 'Шаблон_NDA.docx',
    sourceName: 'nda-template.docx',
    size: 38166,
    uploadedAgo: 860,
    status: 'ready',
    folderId: 'legal',
    scope: 'common',
    owner: 'Юридический отдел',
    access: 'company',
    description: 'Шаблон соглашения о конфиденциальности для подрядчиков и стажёров.',
    tags: ['NDA', 'юристы'],
  }),
  makeFile({
    id: 'file-8',
    name: 'Договор_оказания_услуг_шаблон.docx',
    sourceName: 'service-agreement-template.docx',
    size: 38100,
    uploadedAgo: 1180,
    status: 'ready',
    folderId: 'legal',
    scope: 'common',
    owner: 'Юридический отдел',
    access: 'company',
    description: 'Базовый шаблон договора услуг с этапами и актом приёмки.',
    tags: ['договор', 'шаблон'],
  }),
  makeFile({
    id: 'file-9',
    name: 'Реестр_согласований_договоров.xlsx',
    sourceName: 'contract-approval-register.xlsx',
    size: 5180,
    uploadedAgo: 360,
    status: 'ready',
    folderId: 'legal',
    scope: 'common',
    owner: 'Юридический отдел',
    access: 'shared',
    sharedWith: ['Анна Морозова', 'Олег Смирнов'],
    description: 'Таблица статусов согласования договоров и ответственных владельцев.',
    tags: ['реестр', 'согласования'],
  }),
  makeFile({
    id: 'file-10',
    name: 'Заявка_на_оборудование.xlsx',
    sourceName: 'equipment-request.xlsx',
    size: 5242,
    uploadedAgo: 2520,
    status: 'error',
    folderId: 'finance',
    scope: 'common',
    owner: 'Финансовый отдел',
    access: 'shared',
    sharedWith: ['Иван Петров'],
    description: 'Форма для заказа оборудования и расходных материалов.',
    tags: ['оборудование', 'заявка'],
  }),
  makeFile({
    id: 'file-11',
    name: 'Политика_командировочных_расходов.pdf',
    sourceName: 'business-trip-expense-policy.pdf',
    size: 48487,
    uploadedAgo: 620,
    status: 'ready',
    folderId: 'finance',
    scope: 'common',
    owner: 'Финансовый отдел',
    access: 'company',
    description: 'Лимиты, компенсации и подтверждающие документы для командировок.',
    tags: ['командировки', 'расходы'],
  }),
  makeFile({
    id: 'file-12',
    name: 'Бюджет_онбординга_Q3.xlsx',
    sourceName: 'onboarding-budget-q3.xlsx',
    size: 5158,
    uploadedAgo: 440,
    status: 'ready',
    folderId: 'finance',
    scope: 'common',
    owner: 'Финансовый отдел',
    access: 'shared',
    sharedWith: ['Анна Морозова', 'Олег Смирнов'],
    description: 'План/факт затрат на оборудование, обучение, лицензии и мероприятия.',
    tags: ['бюджет', 'Q3'],
  }),
  makeFile({
    id: 'file-13',
    name: 'Личный_план_стажировки.docx',
    sourceName: 'internship-plan.docx',
    size: 38174,
    uploadedAgo: 35,
    status: 'uploaded',
    folderId: 'my-docs',
    scope: 'personal',
    owner: 'Стажёр',
    access: 'private',
    description: 'Личный план работ на две недели практики по фронтенду.',
    tags: ['практика', 'личное'],
  }),
  makeFile({
    id: 'file-14',
    name: 'Конспект_созвона_с_наставником.txt',
    sourceName: 'mentor-call-notes.txt',
    size: 456,
    uploadedAgo: 12,
    status: 'ready',
    folderId: 'my-notes',
    scope: 'personal',
    owner: 'Стажёр',
    access: 'shared',
    sharedWith: ['Олег Смирнов'],
    description: 'Личные заметки по договорённостям с наставником.',
    tags: ['заметки', 'созвон'],
  }),
  makeFile({
    id: 'file-15',
    name: 'Черновик_служебной_записки.docx',
    sourceName: 'service-note-draft.docx',
    size: 38146,
    uploadedAgo: 180,
    status: 'uploaded',
    folderId: 'my-docs',
    scope: 'personal',
    owner: 'Стажёр',
    access: 'private',
    description: 'Черновик запроса на согласование интерфейса базы знаний.',
    tags: ['черновик', 'записка'],
  }),
  makeFile({
    id: 'file-16',
    name: 'TODO_по_фронтенду.md',
    sourceName: 'frontend-todo.md',
    size: 261,
    uploadedAgo: 7,
    status: 'ready',
    folderId: 'my-notes',
    scope: 'personal',
    owner: 'Стажёр',
    access: 'private',
    description: 'Короткий список задач по фронтенд-части MVP.',
    tags: ['todo', 'frontend'],
  }),
]

export const mockMessages: ChatMessage[] = [
  {
    id: 'msg-1',
    role: 'assistant',
    text: 'Привет! Я корпоративный AI-ассистент. Могу помочь найти регламент, объяснить процесс или подсказать, какой документ открыть.',
    createdAt: minutesAgo(6),
  },
  {
    id: 'msg-2',
    role: 'user',
    text: 'Как оформить отпуск?',
    createdAt: minutesAgo(5),
  },
  {
    id: 'msg-3',
    role: 'assistant',
    text: 'По базе знаний найден регламент оформления отпуска. Коротко: заявление нужно подать заранее, согласовать с руководителем и отправить в HR. Точные сроки лучше сверить в документе.',
    createdAt: minutesAgo(4),
    sources: [mockFiles[0]],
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

  async getColleagues() {
    return mockColleagues
  },
}
