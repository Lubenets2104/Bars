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
export type FileScope = 'common' | 'personal'
export type AccessLevel = 'private' | 'shared' | 'company'
export type FileViewMode = 'list' | 'grid'
export type FileStorageMode = 'seed' | 'cached' | 'session'

export type UploadFileSettings = {
  access: AccessLevel
  sharedWith: string[]
  sharedWithIds?: string[]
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
