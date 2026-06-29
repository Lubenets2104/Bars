import { defineStore } from 'pinia'
import { backendApi } from '@/shared/api/backendApi'
import { mockApi } from '@/shared/api/mockApi'
import { useAuthStore } from '@/shared/stores/auth.store'
import type { AccessLevel, Colleague, FileScope, FileViewMode, KnowledgeFile, KnowledgeFolder, UploadFileSettings } from '@/shared/types'
import { detectFileType } from '@/shared/utils/fileTypes'

const LOCAL_FILES_KEY = 'onboardai.localFiles.v9'
const LOCAL_FOLDERS_KEY = 'onboardai.localFolders.v9'
const PERMISSION_OVERRIDES_KEY = 'onboardai.filePermissionOverrides.v9'
export const PER_FILE_CACHE_LIMIT_BYTES = 25 * 1024 * 1024
export const TOTAL_CACHE_LIMIT_BYTES = 100 * 1024 * 1024

type PermissionOverride = Pick<KnowledgeFile, 'id' | 'access' | 'sharedWith'>
type StoredLocalFile = KnowledgeFile & { url?: string }

function safeParse<T>(value: string | null, fallback: T): T {
  if (!value) return fallback

  try {
    return JSON.parse(value) as T
  } catch {
    return fallback
  }
}

function readFileAsDataUrl(file: File, remainingCacheBytes: number): Promise<string | undefined> {
  if (file.size > PER_FILE_CACHE_LIMIT_BYTES || file.size > remainingCacheBytes) {
    return Promise.resolve(undefined)
  }

  return new Promise((resolve) => {
    const reader = new FileReader()
    reader.onload = () => resolve(typeof reader.result === 'string' ? reader.result : undefined)
    reader.onerror = () => resolve(undefined)
    reader.readAsDataURL(file)
  })
}

function cyrillicScore(value: string) {
  const cyrillic = (value.match(/[А-Яа-яЁё]/g) ?? []).length
  const broken = (value.match(/[�]/g) ?? []).length * 10
  const mojibake = (value.match(/[ÐÑРЃРђРџРў]/g) ?? []).length
  return cyrillic - broken - mojibake
}

function decodeTextBuffer(buffer: ArrayBuffer): string {
  const utf8 = new TextDecoder('utf-8').decode(buffer)
  let decoded = utf8

  try {
    const cp1251 = new TextDecoder('windows-1251').decode(buffer)
    if (cyrillicScore(cp1251) > cyrillicScore(utf8)) decoded = cp1251
  } catch {
    // Some older browsers may not expose windows-1251 in TextDecoder.
  }

  return decoded.replace(/^\uFEFF/, '')
}

async function readTextContent(file: File): Promise<string | undefined> {
  try {
    return decodeTextBuffer(await file.arrayBuffer())
  } catch {
    return undefined
  }
}

function folderBelongsToScope(folder: KnowledgeFolder | undefined, scope: FileScope) {
  return Boolean(folder && folder.scope === scope)
}

function defaultFolderId(scope: FileScope) {
  return scope === 'personal' ? 'my-docs' : 'kb-hr'
}

function dataUrlBytes(value?: string) {
  if (!value?.startsWith('data:')) return 0
  return Math.round(value.length * 0.75)
}

function sanitizeStoredFile(file: KnowledgeFile): StoredLocalFile {
  if (file.url?.startsWith('data:')) return file

  return {
    ...file,
    url: undefined,
    storageMode: 'session',
    description: file.description ?? 'Файл сохранён в списке, но содержимое доступно только в текущей сессии браузера.',
  }
}

export const useFilesStore = defineStore('files', {
  state: () => ({
    folders: [] as KnowledgeFolder[],
    files: [] as KnowledgeFile[],
    colleagues: [] as Colleague[],
    activeScope: 'common' as FileScope,
    activeFolderId: 'all',
    selectedFileId: null as string | null,
    searchQuery: '',
    viewMode: 'list' as FileViewMode,
    backendConnected: false,
  }),

  getters: {
    selectedFile(state): KnowledgeFile | null {
      return state.files.find((file) => file.id === state.selectedFileId) ?? null
    },

    activeFolder(state): KnowledgeFolder | null {
      return state.folders.find((folder) => folder.id === state.activeFolderId) ?? null
    },

    scopeFolders(state): KnowledgeFolder[] {
      return state.folders.filter((folder) => folder.scope === state.activeScope)
    },

    scopedFiles(state): KnowledgeFile[] {
      return state.files.filter((file) => file.scope === state.activeScope)
    },

    filteredFiles(state): KnowledgeFile[] {
      const query = state.searchQuery.trim().toLowerCase()
      const folder = state.folders.find((item) => item.id === state.activeFolderId)
      const isFolderInScope = folderBelongsToScope(folder, state.activeScope)

      const byScope = state.files.filter((file) => file.scope === state.activeScope)
      const byFolder = state.activeFolderId === 'all' || !isFolderInScope
        ? byScope
        : byScope.filter((file) => file.folderId === state.activeFolderId)

      if (!query) return byFolder

      return byFolder.filter((file) => {
        return file.name.toLowerCase().includes(query)
          || file.extension.toLowerCase().includes(query)
          || file.description?.toLowerCase().includes(query)
          || file.textContent?.toLowerCase().includes(query)
          || file.tags?.some((tag) => tag.toLowerCase().includes(query))
          || file.owner.toLowerCase().includes(query)
          || file.sharedWith.some((person) => person.toLowerCase().includes(query))
      })
    },

    cacheLimitBytes() {
      return TOTAL_CACHE_LIMIT_BYTES
    },

    perFileCacheLimitBytes() {
      return PER_FILE_CACHE_LIMIT_BYTES
    },

    cacheUsageBytes(state) {
      return state.files.reduce((sum, file) => sum + dataUrlBytes(file.url), 0)
    },

    cacheUsagePercent(): number {
      return Math.min(100, Math.round((this.cacheUsageBytes / TOTAL_CACHE_LIMIT_BYTES) * 100))
    },

    stats(state) {
      const files = state.files
      return {
        total: files.length,
        ready: files.filter((file) => file.status === 'ready').length,
        processing: files.filter((file) => file.status === 'processing').length,
        personal: files.filter((file) => file.scope === 'personal').length,
        shared: files.filter((file) => file.access === 'shared').length,
        errors: files.filter((file) => file.status === 'error').length,
      }
    },
  },

  actions: {
    async loadInitialData() {
      const authStore = useAuthStore()
      if (!authStore.users.length) await authStore.loadUsers()

      try {
        const [folders, files] = await Promise.all([
          backendApi.getFolders(authStore.userId),
          backendApi.getFiles(authStore.userId),
        ])
        this.folders = folders
        this.files = files
        this.colleagues = backendApi.usersToColleagues(authStore.users, authStore.userId)
        this.backendConnected = true
        return
      } catch {
        this.backendConnected = false
      }

      const seedFolders = (await mockApi.getFolders()).map((folder) => ({ ...folder, isSeed: true }))
      const localFolders = safeParse<KnowledgeFolder[]>(localStorage.getItem(LOCAL_FOLDERS_KEY), [])
      this.folders = [...seedFolders, ...localFolders]

      this.colleagues = await mockApi.getColleagues()
      const seedFiles = await mockApi.getFiles()
      const localFiles = safeParse<KnowledgeFile[]>(localStorage.getItem(LOCAL_FILES_KEY), [])
      const permissionOverrides = safeParse<PermissionOverride[]>(localStorage.getItem(PERMISSION_OVERRIDES_KEY), [])

      this.files = [...seedFiles, ...localFiles].map((file) => {
        const override = permissionOverrides.find((item) => item.id === file.id)
        return override ? { ...file, access: override.access, sharedWith: override.sharedWith } : file
      })
    },

    setActiveScope(scope: FileScope) {
      this.activeScope = scope
      this.activeFolderId = 'all'
      this.selectedFileId = null
    },

    setActiveFolder(folderId: string) {
      this.activeFolderId = folderId
      this.selectedFileId = null
    },

    setViewMode(mode: FileViewMode) {
      this.viewMode = mode
    },

    selectFile(fileId: string) {
      this.selectedFileId = fileId
    },

    closePreview() {
      this.selectedFileId = null
    },

    async createFolder(name: string) {
      const normalizedName = name.trim()
      if (!normalizedName) return

      const authStore = useAuthStore()
      if (this.backendConnected) {
        try {
          const folder = await backendApi.createFolder(normalizedName, this.activeScope, authStore.userId)
          this.folders.push(folder)
          return
        } catch {
          this.backendConnected = false
        }
      }

      this.folders.push({
        id: `local-folder-${crypto.randomUUID()}`,
        name: normalizedName,
        parentId: null,
        scope: this.activeScope,
        isSeed: false,
      })

      this.persistLocalFolders()
    },

    async deleteFolder(folderId: string) {
      const folder = this.folders.find((item) => item.id === folderId)
      if (!folder || folder.isSeed) return

      const authStore = useAuthStore()
      if (this.backendConnected) {
        try {
          await backendApi.deleteFolder(folderId, authStore.userId)
          await this.loadInitialData()
          if (this.activeFolderId === folder.id) this.activeFolderId = 'all'
          return
        } catch {
          this.backendConnected = false
        }
      }

      const fallbackFolderId = defaultFolderId(folder.scope)
      this.files.forEach((file) => {
        if (file.folderId === folder.id) file.folderId = fallbackFolderId
      })
      this.folders = this.folders.filter((item) => item.id !== folder.id)

      if (this.activeFolderId === folder.id) this.activeFolderId = 'all'

      this.persistLocalFolders()
      this.persistLocalFiles()
    },

    async addFiles(rawFiles: File[], settings: UploadFileSettings[] = []) {
      const authStore = useAuthStore()

      if (this.backendConnected) {
        try {
          const created = await backendApi.uploadFiles(rawFiles, settings, authStore.userId)
          this.files = [...created, ...this.files]
          this.activeScope = 'personal'
          this.activeFolderId = 'all'
          return
        } catch {
          this.backendConnected = false
        }
      }

      const createdFiles: KnowledgeFile[] = []

      for (const [index, rawFile] of rawFiles.entries()) {
        const detected = detectFileType(rawFile.name, rawFile.type)
        const remainingCache = Math.max(0, TOTAL_CACHE_LIMIT_BYTES - this.cacheUsageBytes - createdFiles.reduce((sum, file) => sum + dataUrlBytes(file.url), 0))
        const cachedUrl = await readFileAsDataUrl(rawFile, remainingCache)
        const fallbackUrl = cachedUrl ?? URL.createObjectURL(rawFile)
        const targetScope: FileScope = 'personal'
        const activePersonalFolder = this.folders.find((item) => item.id === this.activeFolderId && item.scope === targetScope)
        const folderId = activePersonalFolder?.id ?? defaultFolderId(targetScope)
        const textContent = detected.kind === 'text' ? await readTextContent(rawFile) : undefined
        const accessSettings = settings[index]
        const access = accessSettings?.access ?? 'private'
        const sharedWith = access === 'shared' ? accessSettings?.sharedWith ?? [] : []

        createdFiles.push({
          id: `local-${crypto.randomUUID()}`,
          name: rawFile.name,
          kind: detected.kind,
          extension: detected.extension,
          mimeType: rawFile.type || detected.mimeType,
          size: rawFile.size,
          uploadedAt: new Date().toISOString(),
          status: detected.kind === 'unknown' ? 'error' : 'uploaded',
          folderId,
          scope: targetScope,
          owner: authStore.user?.name ?? 'Стажёр',
          ownerId: authStore.userId,
          access,
          sharedWith,
          sharedWithIds: access === 'shared' ? accessSettings?.sharedWithIds ?? [] : [],
          url: fallbackUrl,
          textContent,
          description: cachedUrl
            ? detected.preview
            : `${detected.preview} Содержимое доступно до перезагрузки страницы: файл больше локального лимита или временное хранилище браузера заполнено.`,
          tags: cachedUrl ? ['локально', 'кеш'] : ['локально', 'сессия'],
          isSeed: false,
          storageMode: cachedUrl ? 'cached' : 'session',
        })
      }

      this.files = [...createdFiles, ...this.files]
      this.activeScope = 'personal'
      this.activeFolderId = 'all'
      this.persistLocalFiles()
    },

    async ensureTextContent(fileId: string) {
      const file = this.files.find((item) => item.id === fileId)
      if (!file || file.kind !== 'text' || file.textContent || !file.previewUrl && !file.url) return

      try {
        const response = await fetch(file.previewUrl ?? file.url ?? '')
        const contentType = response.headers.get('content-type') ?? ''
        if (contentType.includes('text/html')) {
          const markup = await response.text()
          const parsed = new DOMParser().parseFromString(markup, 'text/html')
          file.textContent = parsed.querySelector('pre')?.textContent ?? parsed.body.textContent ?? ''
          return
        }
        const buffer = await response.arrayBuffer()
        file.textContent = decodeTextBuffer(buffer)
      } catch {
        file.textContent = 'Не удалось прочитать текстовый файл. Исходник можно скачать и открыть локально.'
      }
    },

    async deleteFile(fileId: string) {
      const authStore = useAuthStore()
      const file = this.files.find((item) => item.id === fileId)

      if (this.backendConnected && !fileId.startsWith('local-')) {
        try {
          await backendApi.deleteFile(fileId, authStore.userId)
          this.files = this.files.filter((item) => item.id !== fileId)
          if (this.selectedFileId === fileId) this.selectedFileId = null
          return
        } catch {
          this.backendConnected = false
        }
      }

      if (file?.url && file.url.startsWith('blob:')) URL.revokeObjectURL(file.url)
      this.files = this.files.filter((item) => item.id !== fileId)

      if (this.selectedFileId === fileId) {
        this.selectedFileId = null
      }

      this.persistLocalFiles()
      this.persistPermissionOverrides()
    },

    markAsProcessing(fileId: string) {
      const file = this.files.find((item) => item.id === fileId)
      if (file) file.status = 'processing'
      this.persistLocalFiles()
    },

    async updateAccess(fileId: string, access: AccessLevel) {
      const file = this.files.find((item) => item.id === fileId)
      if (!file) return
      const authStore = useAuthStore()
      const sharedWith = access === 'shared' ? file.sharedWith : []
      const sharedWithIds = access === 'shared' ? file.sharedWithIds ?? [] : []

      if (this.backendConnected && !fileId.startsWith('local-')) {
        try {
          const updated = await backendApi.updateFilePermissions(fileId, access, sharedWith, sharedWithIds, authStore.userId)
          this.files = this.files.map((item) => item.id === fileId ? updated : item)
          return
        } catch {
          this.backendConnected = false
        }
      }

      file.access = access
      if (access !== 'shared') {
        file.sharedWith = []
        file.sharedWithIds = []
      }
      this.persistLocalFiles()
      this.persistPermissionOverrides()
    },

    async shareWithColleague(fileId: string, colleagueName: string) {
      const file = this.files.find((item) => item.id === fileId)
      if (!file || !colleagueName) return
      const colleague = this.colleagues.find((item) => item.name === colleagueName)

      file.access = 'shared'
      if (!file.sharedWith.includes(colleagueName)) file.sharedWith.push(colleagueName)
      if (colleague?.id && !file.sharedWithIds?.includes(colleague.id)) {
        file.sharedWithIds = [...(file.sharedWithIds ?? []), colleague.id]
      }

      const authStore = useAuthStore()
      if (this.backendConnected && !fileId.startsWith('local-')) {
        try {
          const updated = await backendApi.updateFilePermissions(fileId, 'shared', file.sharedWith, file.sharedWithIds ?? [], authStore.userId)
          this.files = this.files.map((item) => item.id === fileId ? updated : item)
          return
        } catch {
          this.backendConnected = false
        }
      }

      this.persistLocalFiles()
      this.persistPermissionOverrides()
    },

    async unshareWithColleague(fileId: string, colleagueName: string) {
      const file = this.files.find((item) => item.id === fileId)
      if (!file) return
      const colleague = this.colleagues.find((item) => item.name === colleagueName)

      file.sharedWith = file.sharedWith.filter((person) => person !== colleagueName)
      if (colleague?.id) file.sharedWithIds = (file.sharedWithIds ?? []).filter((id) => id !== colleague.id)
      if (!file.sharedWith.length && file.access === 'shared') file.access = 'private'

      const authStore = useAuthStore()
      if (this.backendConnected && !fileId.startsWith('local-')) {
        try {
          const updated = await backendApi.updateFilePermissions(fileId, file.access, file.sharedWith, file.sharedWithIds ?? [], authStore.userId)
          this.files = this.files.map((item) => item.id === fileId ? updated : item)
          return
        } catch {
          this.backendConnected = false
        }
      }

      this.persistLocalFiles()
      this.persistPermissionOverrides()
    },

    persistLocalFiles() {
      const localFiles = this.files.filter((file) => !file.isSeed && file.id.startsWith('local-')).map(sanitizeStoredFile)

      try {
        localStorage.setItem(LOCAL_FILES_KEY, JSON.stringify(localFiles))
      } catch {
        const metadataOnly = localFiles.map((file) => ({
          ...file,
          url: undefined,
          storageMode: 'session' as const,
          description: file.description ?? 'Метаданные сохранены, содержимое будет доступно после подключения backend-хранилища.',
        }))
        localStorage.setItem(LOCAL_FILES_KEY, JSON.stringify(metadataOnly))
      }
    },

    persistLocalFolders() {
      const localFolders = this.folders.filter((folder) => !folder.isSeed && folder.id.startsWith('local-folder-'))
      localStorage.setItem(LOCAL_FOLDERS_KEY, JSON.stringify(localFolders))
    },

    persistPermissionOverrides() {
      const overrides = this.files.map((file) => ({
        id: file.id,
        access: file.access,
        sharedWith: file.sharedWith,
      }))

      localStorage.setItem(PERMISSION_OVERRIDES_KEY, JSON.stringify(overrides))
    },
  },
})
