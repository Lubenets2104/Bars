import { apiConfig } from '@/shared/api/client'
import type { AccessLevel, ChatMessage, Colleague, FileScope, KnowledgeFile, KnowledgeFolder, NotificationItem, UploadFileSettings, UserProfile } from '@/shared/types'

function apiPath(path: string, userId?: string) {
  const url = new URL(`${apiConfig.API_BASE_URL}${path}`)
  if (userId) url.searchParams.set('userId', userId)
  return url.toString()
}

async function jsonRequest<T>(path: string, options: RequestInit = {}, userId?: string): Promise<T> {
  const response = await fetch(apiPath(path, userId), {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  })

  if (!response.ok) {
    const detail = await response.text().catch(() => '')
    throw new Error(`API error ${response.status}: ${detail || response.statusText}`)
  }

  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

function withAbsoluteLinks(file: KnowledgeFile, userId?: string): KnowledgeFile {
  const makeAbsolute = (value?: string) => {
    if (!value) return value
    if (value.startsWith('http://') || value.startsWith('https://') || value.startsWith('blob:') || value.startsWith('data:')) return value
    return `${apiConfig.API_BASE_URL.replace(/\/api$/, '')}${value}`
  }

  const addUser = (value?: string) => {
    const absolute = makeAbsolute(value)
    if (!absolute || !userId || absolute.startsWith('blob:') || absolute.startsWith('data:')) return absolute
    const url = new URL(absolute)
    url.searchParams.set('userId', userId)
    return url.toString()
  }

  return {
    ...file,
    url: addUser(file.url),
    previewUrl: addUser(file.previewUrl),
  }
}

function makeAbsoluteApiUrl(value?: string | null) {
  if (!value) return value
  if (value.startsWith('http://') || value.startsWith('https://') || value.startsWith('blob:') || value.startsWith('data:')) return value
  return `${apiConfig.API_BASE_URL.replace(/\/api$/, '')}${value}`
}

function withAbsoluteChatAudio(message: ChatMessage): ChatMessage {
  return {
    ...message,
    audioUrl: makeAbsoluteApiUrl(message.audioUrl),
  }
}

export const backendApi = {
  async health() {
    return jsonRequest<{ status: string }>('/health')
  },

  async getUsers(): Promise<UserProfile[]> {
    return jsonRequest<UserProfile[]>('/auth/users')
  },

  async login(userId: string): Promise<UserProfile> {
    const response = await jsonRequest<{ user: UserProfile }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ userId }),
    })
    return response.user
  },

  async getFolders(userId: string): Promise<KnowledgeFolder[]> {
    return jsonRequest<KnowledgeFolder[]>('/folders', {}, userId)
  },

  async createFolder(name: string, scope: FileScope, userId: string): Promise<KnowledgeFolder> {
    return jsonRequest<KnowledgeFolder>('/folders', {
      method: 'POST',
      body: JSON.stringify({ name, scope }),
    }, userId)
  },

  async deleteFolder(folderId: string, userId: string): Promise<void> {
    await jsonRequest<void>(`/folders/${folderId}`, { method: 'DELETE' }, userId)
  },

  async getFiles(userId: string): Promise<KnowledgeFile[]> {
    const files = await jsonRequest<KnowledgeFile[]>('/files', {}, userId)
    return files.map((file) => withAbsoluteLinks(file, userId))
  },

  async uploadFiles(files: File[], settings: UploadFileSettings[], userId: string): Promise<KnowledgeFile[]> {
    const formData = new FormData()
    files.forEach((file) => formData.append('files', file))
    formData.append('userId', userId)
    formData.append('settings', JSON.stringify(settings.map((item) => ({
      access: item.access,
      sharedWith: item.sharedWith,
      sharedWithIds: item.sharedWithIds ?? [],
      scope: item.scope ?? (item.access === 'company' ? 'common' : 'personal'),
    }))))

    const response = await fetch(`${apiConfig.API_BASE_URL}/files/upload`, {
      method: 'POST',
      body: formData,
    })

    if (!response.ok) {
      const detail = await response.text().catch(() => '')
      throw new Error(`Upload error ${response.status}: ${detail || response.statusText}`)
    }

    const created = await response.json() as KnowledgeFile[]
    return created.map((file) => withAbsoluteLinks(file, userId))
  },

  async deleteFile(fileId: string, userId: string): Promise<void> {
    await jsonRequest<void>(`/files/${fileId}`, { method: 'DELETE' }, userId)
  },

  async updateFilePermissions(fileId: string, access: AccessLevel, sharedWith: string[], sharedWithIds: string[], userId: string): Promise<KnowledgeFile> {
    const file = await jsonRequest<KnowledgeFile>(`/files/${fileId}/permissions`, {
      method: 'PATCH',
      body: JSON.stringify({ access, sharedWith, sharedWithIds }),
    }, userId)
    return withAbsoluteLinks(file, userId)
  },

  async indexFile(fileId: string, userId: string): Promise<KnowledgeFile> {
    const response = await jsonRequest<{ file: KnowledgeFile }>(`/rag/files/${fileId}/index`, {
      method: 'POST',
    }, userId)
    return withAbsoluteLinks(response.file, userId)
  },

  async getChatHistory(userId: string): Promise<ChatMessage[]> {
    const response = await jsonRequest<{ messages: ChatMessage[] }>('/chat/history', {}, userId)
    return response.messages.map(withAbsoluteChatAudio)
  },

  async clearChatHistory(userId: string): Promise<void> {
    await jsonRequest<void>('/chat/history', { method: 'DELETE' }, userId)
  },



  async getNotifications(userId: string): Promise<NotificationItem[]> {
    return jsonRequest<NotificationItem[]>('/notifications', {}, userId)
  },

  async markNotificationRead(notificationId: string, userId: string): Promise<NotificationItem> {
    return jsonRequest<NotificationItem>(`/notifications/${notificationId}/read`, { method: 'PATCH' }, userId)
  },

  async sendChat(message: string, userId: string): Promise<ChatMessage> {
    const response = await jsonRequest<{ message: ChatMessage }>('/chat', {
      method: 'POST',
      body: JSON.stringify({ message }),
    }, userId)
    return withAbsoluteChatAudio(response.message)
  },

  async getDirectMessages(toUserId: string, fromUserId: string): Promise<ChatMessage[]> {
    const url = new URL(`${apiConfig.API_BASE_URL}/direct-messages/history`)
    url.searchParams.set('from_user_id', fromUserId)
    url.searchParams.set('to_user_id', toUserId)
    const response = await fetch(url.toString())
    if (!response.ok) throw new Error(`API error ${response.status}`)
    const data = await response.json() as { messages: ChatMessage[] }
    return data.messages
  },

  async sendDirectMessage(text: string, toUserId: string, fromUserId: string): Promise<ChatMessage> {
    const response = await jsonRequest<{ message: ChatMessage }>('/direct-messages/send', {
      method: 'POST',
      body: JSON.stringify({ text, to_user_id: toUserId, from_user_id: fromUserId }),
    })
    return response.message
  },

  async getRagStatus(): Promise<{
    totalFiles: number
    indexedFiles: number
    openaiEnabled: boolean
    openaiCompatibleEnabled: boolean
    localEmbeddingsEnabled: boolean
  }> {
    return jsonRequest<{
      totalFiles: number
      indexedFiles: number
      openaiEnabled: boolean
      openaiCompatibleEnabled: boolean
      localEmbeddingsEnabled: boolean
    }>('/rag/status')
  },

  async reindexAll(userId: string): Promise<{
    totalFiles: number
    indexedFiles: number
    openaiEnabled: boolean
    openaiCompatibleEnabled: boolean
    localEmbeddingsEnabled: boolean
  }> {
    return jsonRequest<{
      totalFiles: number
      indexedFiles: number
      openaiEnabled: boolean
      openaiCompatibleEnabled: boolean
      localEmbeddingsEnabled: boolean
    }>('/rag/reindex', { method: 'POST' }, userId)
  },

  async getMetaSchema(): Promise<{
    users: Record<string, string>
    roles: Record<string, string>
    departments: string[]
    fileKinds: string[]
    accessLevels: string[]
    scopes: string[]
  }> {
    return jsonRequest<{
      users: Record<string, string>
      roles: Record<string, string>
      departments: string[]
      fileKinds: string[]
      accessLevels: string[]
      scopes: string[]
    }>('/meta/schema')
  },

  usersToColleagues(users: UserProfile[], currentUserId?: string): Colleague[] {
    return users
      .filter((user) => user.id !== currentUserId)
      .map((user) => ({
        id: user.id,
        name: user.name,
        role: user.roleLabel || user.role,
        department: user.department,
      }))
  },
}
