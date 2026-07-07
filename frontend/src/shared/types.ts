export type FileKind =
  | 'pdf'
  | 'word'
  | 'excel'
  | 'powerpoint'
  | 'text'
  | 'image'
  | 'archive'
  | 'unknown'

export type FileStatus = 'uploaded' | 'processing' | 'ready' | 'error'
export type FileScope = 'common' | 'personal' | 'shared'
export type AccessLevel = 'private' | 'shared' | 'company'
export type FileViewMode = 'list' | 'grid'
export type FileStorageMode = 'seed' | 'cached' | 'session' | 'server'

export type UploadFileSettings = {
  access: AccessLevel
  sharedWith: string[]
  sharedWithIds?: string[]
  scope?: FileScope
}

export type KnowledgeFile = {
  id: string
  name: string
  kind: FileKind
  extension: string
  mimeType: string
  size: number
  uploadedAt: string
  status: FileStatus
  folderId: string
  scope: FileScope
  owner: string
  access: AccessLevel
  sharedWith: string[]
  sharedWithIds?: string[]
  ownerId?: string
  url?: string
  previewUrl?: string
  textContent?: string
  description?: string
  tags?: string[]
  isSeed?: boolean
  storageMode?: FileStorageMode
}

export type KnowledgeFolder = {
  id: string
  name: string
  parentId: string | null
  scope: FileScope
  color?: string
  isSeed?: boolean
}

export type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  text: string
  createdAt: string
  sources?: KnowledgeFile[]
  audioUrl?: string | null
}

export type DirectMessage = {
  id: string
  employeeId: string
  senderId: string
  text: string
  createdAt: string
}
export type UserProfile = {
  id: string
  name: string
  email?: string
  role: string
  roleLabel?: string
  department: string
  departmentId?: string
  position?: string
  isActive?: boolean
}

export type Colleague = {
  id: string
  name: string
  role: string
  department: string
}

export type ConversationParticipant = {
  id: string
  name: string
}

export type LastMessage = {
  senderId: string
  text: string
  fileName?: string
  timestamp: string
}

export type EmployeeConversation = {
  id: string
  participants: ConversationParticipant[]
  lastMessage?: LastMessage
  lastMessageAt: string
  unreadCount?: number
}


export type NotificationItem = {
  id: string
  userId: string
  type: string
  title: string
  text: string
  fileId?: string | null
  folderId?: string | null
  fileIds?: string[] | null
  createdAt: string
  isRead: boolean
}
