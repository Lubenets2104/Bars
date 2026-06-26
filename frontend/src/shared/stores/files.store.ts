import { defineStore } from 'pinia'
import { mockApi } from '@/shared/api/mockApi'
import type { AccessLevel, Colleague, FileScope, FileViewMode, KnowledgeFile, KnowledgeFolder } from '@/shared/types'
import { detectFileType } from '@/shared/utils/fileTypes'

const LOCAL_FILES_KEY = 'onboardai.localFiles.v2'
const PERMISSION_OVERRIDES_KEY = 'onboardai.filePermissionOverrides.v2'
const CACHE_LIMIT_BYTES = 3 * 1024 * 1024

type PermissionOverride = Pick<KnowledgeFile, 'id' | 'access' | 'sharedWith'>

function safeParse<T>(value: string | null, fallback: T): T {
  if (!value) return fallback

  try {
    return JSON.parse(value) as T
  } catch {
    return fallback
  }
}

function readFileAsDataUrl(file: File): Promise<string | undefined> {
  if (file.size > CACHE_LIMIT_BYTES) return Promise.resolve(undefined)

  return new Promise((resolve) => {
    const reader = new FileReader()
    reader.onload = () => resolve(typeof reader.result === 'string' ? reader.result : undefined)
    reader.onerror = () => resolve(undefined)
    reader.readAsDataURL(file)
  })
}

function folderBelongsToScope(folder: KnowledgeFolder | undefined, scope: FileScope) {
  return Boolean(folder && folder.scope === scope)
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
          || file.tags?.some((tag) => tag.toLowerCase().includes(query))
          || file.owner.toLowerCase().includes(query)
          || file.sharedWith.some((person) => person.toLowerCase().includes(query))
      })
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
      this.folders = await mockApi.getFolders()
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

    async addFiles(rawFiles: File[]) {
      const createdFiles = await Promise.all(rawFiles.map(async (rawFile) => {
        const detected = detectFileType(rawFile.name, rawFile.type)
        const cachedUrl = await readFileAsDataUrl(rawFile)
        const fallbackUrl = URL.createObjectURL(rawFile)
        const folder = this.folders.find((item) => item.id === this.activeFolderId && item.scope === this.activeScope)
        const folderId = folder?.id ?? (this.activeScope === 'personal' ? 'my-docs' : 'hr')

        return {
          id: `local-${crypto.randomUUID()}`,
          name: rawFile.name,
          kind: detected.kind,
          extension: detected.extension,
          mimeType: rawFile.type || detected.mimeType,
          size: rawFile.size,
          uploadedAt: new Date().toISOString(),
          status: detected.kind === 'unknown' ? 'error' : 'uploaded',
          folderId,
          scope: this.activeScope,
          owner: 'Стажёр',
          access: this.activeScope === 'personal' ? 'private' : 'company',
          sharedWith: [],
          url: cachedUrl ?? fallbackUrl,
          description: detected.preview,
          tags: ['локально'],
          isSeed: false,
        } satisfies KnowledgeFile
      }))

      this.files = [...createdFiles, ...this.files]
      this.persistLocalFiles()
    },

    deleteFile(fileId: string) {
      const file = this.files.find((item) => item.id === fileId)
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

    updateAccess(fileId: string, access: AccessLevel) {
      const file = this.files.find((item) => item.id === fileId)
      if (!file) return

      file.access = access
      if (access !== 'shared') file.sharedWith = []
      this.persistLocalFiles()
      this.persistPermissionOverrides()
    },

    shareWithColleague(fileId: string, colleagueName: string) {
      const file = this.files.find((item) => item.id === fileId)
      if (!file || !colleagueName) return

      file.access = 'shared'
      if (!file.sharedWith.includes(colleagueName)) {
        file.sharedWith.push(colleagueName)
      }

      this.persistLocalFiles()
      this.persistPermissionOverrides()
    },

    unshareWithColleague(fileId: string, colleagueName: string) {
      const file = this.files.find((item) => item.id === fileId)
      if (!file) return

      file.sharedWith = file.sharedWith.filter((person) => person !== colleagueName)
      if (!file.sharedWith.length && file.access === 'shared') file.access = 'private'

      this.persistLocalFiles()
      this.persistPermissionOverrides()
    },

    persistLocalFiles() {
      const localFiles = this.files.filter((file) => !file.isSeed)
      localStorage.setItem(LOCAL_FILES_KEY, JSON.stringify(localFiles))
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
