import { defineStore } from 'pinia'
import { mockApi } from '@/shared/api/mockApi'
import type { KnowledgeFile, KnowledgeFolder } from '@/shared/types'
import { detectFileType } from '@/shared/utils/fileTypes'

export const useFilesStore = defineStore('files', {
  state: () => ({
    folders: [] as KnowledgeFolder[],
    files: [] as KnowledgeFile[],
    activeFolderId: 'root',
    selectedFileId: null as string | null,
    searchQuery: '',
  }),

  getters: {
    selectedFile(state): KnowledgeFile | null {
      return state.files.find((file) => file.id === state.selectedFileId) ?? null
    },

    activeFolder(state): KnowledgeFolder | null {
      return state.folders.find((folder) => folder.id === state.activeFolderId) ?? null
    },

    childFolders(state): KnowledgeFolder[] {
      return state.folders.filter((folder) => folder.parentId === state.activeFolderId)
    },

    filteredFiles(state): KnowledgeFile[] {
      const query = state.searchQuery.trim().toLowerCase()
      const byFolder = state.activeFolderId === 'root'
        ? state.files
        : state.files.filter((file) => file.folderId === state.activeFolderId)

      if (!query) return byFolder

      return byFolder.filter((file) => {
        return file.name.toLowerCase().includes(query)
          || file.extension.toLowerCase().includes(query)
          || file.description?.toLowerCase().includes(query)
      })
    },

    stats(state) {
      return {
        total: state.files.length,
        ready: state.files.filter((file) => file.status === 'ready').length,
        processing: state.files.filter((file) => file.status === 'processing').length,
        errors: state.files.filter((file) => file.status === 'error').length,
      }
    },
  },

  actions: {
    async loadInitialData() {
      this.folders = await mockApi.getFolders()
      this.files = await mockApi.getFiles()
    },

    setActiveFolder(folderId: string) {
      this.activeFolderId = folderId
      this.selectedFileId = null
    },

    selectFile(fileId: string) {
      this.selectedFileId = fileId
    },

    closePreview() {
      this.selectedFileId = null
    },

    addFiles(rawFiles: File[]) {
      const createdFiles: KnowledgeFile[] = rawFiles.map((rawFile) => {
        const detected = detectFileType(rawFile.name, rawFile.type)

        return {
          id: `local-${crypto.randomUUID()}`,
          name: rawFile.name,
          kind: detected.kind,
          extension: detected.extension,
          mimeType: rawFile.type || 'application/octet-stream',
          size: rawFile.size,
          uploadedAt: new Date().toISOString(),
          status: detected.kind === 'unknown' ? 'error' : 'uploaded',
          folderId: this.activeFolderId === 'root' ? 'hr' : this.activeFolderId,
          url: URL.createObjectURL(rawFile),
          description: detected.preview,
        }
      })

      this.files = [...createdFiles, ...this.files]
    },

    deleteFile(fileId: string) {
      const file = this.files.find((item) => item.id === fileId)
      if (file?.url) URL.revokeObjectURL(file.url)
      this.files = this.files.filter((item) => item.id !== fileId)

      if (this.selectedFileId === fileId) {
        this.selectedFileId = null
      }
    },

    markAsProcessing(fileId: string) {
      const file = this.files.find((item) => item.id === fileId)
      if (file) file.status = 'processing'
    },
  },
})
