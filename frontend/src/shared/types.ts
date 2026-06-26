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
  url?: string
  description?: string
}

export type KnowledgeFolder = {
  id: string
  name: string
  parentId: string | null
  color?: string
}

export type ChatMessage = {
  id: string
  role: 'user' | 'assistant'
  text: string
  createdAt: string
  sources?: KnowledgeFile[]
}

export type UserProfile = {
  name: string
  role: string
  department: string
}
