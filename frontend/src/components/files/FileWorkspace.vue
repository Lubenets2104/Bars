<script setup lang="ts">
import { computed, ref } from 'vue'
import FileTree from '@/components/files/FileTree.vue'
import FileUploadZone from '@/components/files/FileUploadZone.vue'
import FileUploadReviewModal from '@/components/files/FileUploadReviewModal.vue'
import FileList from '@/components/files/FileList.vue'
import FileDetailsDrawer from '@/components/files/FileDetailsDrawer.vue'
import { useFilesStore } from '@/shared/stores/files.store'
import { useAuthStore } from '@/shared/stores/auth.store'
import { scopeLabel } from '@/shared/utils/format'
import type { UploadFileSettings } from '@/shared/types'

const filesStore = useFilesStore()
const authStore = useAuthStore()
const uploadInputRef = ref<HTMLInputElement | null>(null)
const isUploading = ref(false)
const pendingFiles = ref<File[]>([])
const activeFolderName = computed(() => filesStore.activeFolder?.name ?? 'Все документы')
const headingTitle = computed(() => `${scopeLabel(filesStore.activeScope)} · ${activeFolderName.value}`)
const selectedCount = computed(() => filesStore.selectedFileIds.length)
const isSuperAdmin = computed(() => authStore.user?.role === 'super_admin')
const canUploadInCurrentScope = computed(() => filesStore.activeScope !== 'common' || isSuperAdmin.value)
const uploadDisabledReason = computed(() => canUploadInCurrentScope.value ? '' : 'Общую базу знаний пополняет только главный администратор.')

function openUploadReview(fileList: FileList | File[] | null) {
  if (!canUploadInCurrentScope.value || !fileList?.length) return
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
          <button class="primary-button toolbar-upload-button" :disabled="isUploading || !canUploadInCurrentScope" :title="uploadDisabledReason" @click="canUploadInCurrentScope && uploadInputRef?.click()">
            <span>＋</span>
            {{ isUploading ? 'Загрузка...' : 'Загрузить файл' }}
          </button>
          <button
            class="secondary-button toolbar-select-button"
            :class="{ 'toolbar-select-button--active': filesStore.isSelectionMode }"
            @click="filesStore.setSelectionMode(!filesStore.isSelectionMode)"
          >
            {{ filesStore.isSelectionMode ? 'Отменить выбор' : 'Выбрать файлы' }}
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

      <FileUploadZone
        v-if="canUploadInCurrentScope"
        @choose-files="uploadInputRef?.click()"
        @files-selected="openUploadReview"
      />
      <div v-else class="upload-locked-note">
        <strong>Загрузка в общую базу ограничена.</strong>
        <span>Корпоративные регламенты публикует только главный администратор. Вы можете загружать личные документы или делиться ими по списку.</span>
      </div>

      <div v-if="filesStore.isSelectionMode" class="bulk-actions-panel">
        <div>
          <strong>Выбрано: {{ selectedCount }}</strong>
          <span>Можно применить действие сразу к нескольким документам.</span>
        </div>
        <div class="bulk-actions-panel__buttons">
          <button class="secondary-button" @click="filesStore.selectAllFiltered()">Выбрать всё</button>
          <button class="secondary-button" :disabled="!selectedCount" @click="filesStore.bulkUpdateAccess('private')">Только я</button>
          <button v-if="isSuperAdmin" class="secondary-button" :disabled="!selectedCount" @click="filesStore.bulkUpdateAccess('company')">Компания</button>
          <button class="danger-button" :disabled="!selectedCount" @click="filesStore.deleteSelectedFiles()">Удалить</button>
        </div>
      </div>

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
