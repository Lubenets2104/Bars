<script setup lang="ts">
import { computed, ref } from 'vue'
import FileTree from '@/components/files/FileTree.vue'
import FileUploadZone from '@/components/files/FileUploadZone.vue'
import FileUploadReviewModal from '@/components/files/FileUploadReviewModal.vue'
import FileList from '@/components/files/FileList.vue'
import FileDetailsDrawer from '@/components/files/FileDetailsDrawer.vue'
import { useFilesStore } from '@/shared/stores/files.store'
import { scopeLabel } from '@/shared/utils/format'
import type { UploadFileSettings } from '@/shared/types'

const filesStore = useFilesStore()
const uploadInputRef = ref<HTMLInputElement | null>(null)
const isUploading = ref(false)
const pendingFiles = ref<File[]>([])
const activeFolderName = computed(() => filesStore.activeFolder?.name ?? 'Все документы')
const headingTitle = computed(() => `${scopeLabel(filesStore.activeScope)} · ${activeFolderName.value}`)

function openUploadReview(fileList: FileList | File[] | null) {
  if (!fileList?.length) return
  pendingFiles.value = Array.from(fileList)
  if (uploadInputRef.value) uploadInputRef.value.value = ''
}

function cancelUploadReview() {
  if (isUploading.value) return
  pendingFiles.value = []
  if (uploadInputRef.value) uploadInputRef.value.value = ''
}

async function confirmUpload(files: File[], settings: UploadFileSettings[]) {
  if (!files.length) return

  isUploading.value = true
  await filesStore.addFiles(files, settings)
  isUploading.value = false
  pendingFiles.value = []

  if (uploadInputRef.value) uploadInputRef.value.value = ''
}
</script>

<template>
  <div class="files-layout">
    <FileTree />

    <section class="files-content">
      <div class="section-heading section-heading--files">
        <div>
          <p class="eyebrow">Документы и регламенты</p>
          <h2>{{ headingTitle }}</h2>
        </div>
        <div class="files-toolbar">
          <input
            ref="uploadInputRef"
            type="file"
            multiple
            hidden
            accept=".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.md,.csv,.png,.jpg,.jpeg"
            @change="openUploadReview(($event.target as HTMLInputElement).files)"
          />
          <button class="primary-button toolbar-upload-button" :disabled="isUploading" @click="uploadInputRef?.click()">
            <span>＋</span>
            {{ isUploading ? 'Загрузка...' : 'Загрузить файл' }}
          </button>
          <div class="view-toggle" aria-label="Режим отображения">
            <button
              :class="{ 'view-toggle__button--active': filesStore.viewMode === 'list' }"
              @click="filesStore.setViewMode('list')"
            >
              Список
            </button>
            <button
              :class="{ 'view-toggle__button--active': filesStore.viewMode === 'grid' }"
              @click="filesStore.setViewMode('grid')"
            >
              Сетка
            </button>
          </div>
          <div class="search-box">
            <span>⌕</span>
            <input v-model="filesStore.searchQuery" placeholder="Поиск по файлам" />
          </div>
        </div>
      </div>

      <FileUploadZone @choose-files="uploadInputRef?.click()" @files-selected="openUploadReview" />
      <FileList />
    </section>

    <FileDetailsDrawer />

    <FileUploadReviewModal
      v-if="pendingFiles.length"
      :files="pendingFiles"
      :is-uploading="isUploading"
      @cancel="cancelUploadReview"
      @confirm="confirmUpload"
    />
  </div>
</template>
