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
import type { UploadFileSettings, FileScope } from '@/shared/types'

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

const scopes: { id: FileScope; label: string; hint: string }[] = [
  { id: 'common', label: 'Общая база', hint: 'регламенты компании' },
  { id: 'personal', label: 'Личные файлы', hint: 'только ваши документы' },
  { id: 'shared', label: 'Полученные', hint: 'документы от коллег' },
]

function countScope(scope: FileScope) {
  return filesStore.files.filter((file) => file.scope === scope).length
}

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
      <div class="mobile-scope-nav">
        <button
          v-for="scope in scopes"
          :key="scope.id"
          class="mobile-scope-nav__item"
          :class="{ 'mobile-scope-nav__item--active': filesStore.activeScope === scope.id }"
          @click="filesStore.setActiveScope(scope.id)"
        >
          <span class="mobile-scope-nav__label">{{ scope.label }}</span>
          <span class="mobile-scope-nav__count">{{ countScope(scope.id) }}</span>
        </button>
      </div>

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
            <svg viewBox="0 0 20 20" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M10 4v12M4 10h12" /></svg>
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
            <span class="search-box__icon"><svg viewBox="0 0 20 20" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><circle cx="9" cy="9" r="5.5" /><path d="m13.5 13.5 3.5 3.5" /></svg></span>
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

<style scoped>
.files-layout {
  position: relative;
  display: grid;
  grid-template-columns: 260px minmax(0, 1fr);
  gap: 18px;
  height: 100%;
  min-height: 0;
  padding: 20px;
}

.file-tree {
  padding: 16px;
  overflow-y: auto;
}

.tree-root,
.tree-item {
  justify-content: flex-start;
}

.tree-root strong,
.tree-item strong {
  margin-left: auto;
  color: var(--muted);
  font-size: 12px;
}

.tree-section-title {
  margin: 18px 12px 8px;
  color: var(--muted);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.folder-icon {
  color: #7d8da3;
}

.files-content {
  min-width: 0;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 20px;
  scrollbar-gutter: stable;
}

.section-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 18px;
}

.section-heading--files {
  position: sticky;
  top: 0;
  z-index: 2;
  padding: 4px 0;
  background: transparent;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 300px;
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: 0 12px;
  background: #fff;
}

.search-box input {
  border: 0;
  height: 42px;
  padding: 0;
}

.toolbar-upload-button {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 48px;
  white-space: nowrap;
}

.toolbar-upload-button span {
  font-size: 18px;
  line-height: 1;
}

.view-toggle {
  display: inline-flex;
  align-items: center;
  padding: 5px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #ffffff;
}

.view-toggle button {
  border: 0;
  min-height: 36px;
  padding: 0 14px;
  border-radius: 6px;
  color: var(--muted);
  background: transparent;
  font-weight: 600;
}

.view-toggle__button--active {
  color: var(--accent) !important;
  background: var(--accent-soft) !important;
}

.files-toolbar {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 10px;
}

.bulk-actions-panel {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 12px;
  padding: 13px 14px;
  border: 1px solid rgba(46, 89, 74, .24);
  border-radius: 10px;
  background: var(--accent-soft);
}

.bulk-actions-panel strong,
.bulk-actions-panel span {
  display: block;
}

.bulk-actions-panel span {
  margin-top: 3px;
  color: var(--muted);
  font-size: 12px;
}

.bulk-actions-panel__buttons {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.upload-locked-note {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 18px 20px;
  border: 1px dashed rgba(127, 143, 172, 0.55);
  border-radius: 10px;
  background: var(--fill-soft);
  color: #475569;
  margin-bottom: 18px;
}

.upload-locked-note strong {
  color: #1f2937;
}

.mobile-scope-nav {
  display: none;
  gap: 8px;
  margin-bottom: 16px;
}

.mobile-scope-nav__item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 10px 8px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: #fff;
  color: var(--muted);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.mobile-scope-nav__item--active {
  border-color: rgba(46, 89, 74, 0.32);
  background: var(--accent-soft);
  color: var(--accent);
}

.mobile-scope-nav__count {
  font-size: 11px;
  font-weight: 600;
  opacity: 0.7;
}

@media (max-width: 1024px) {
  .files-layout {
    grid-template-columns: 1fr;
    padding: 14px;
    gap: 14px;
  }

  .file-tree {
    display: none;
  }

  .mobile-scope-nav {
    display: flex;
  }

  .search-box {
    min-width: 200px;
  }

  .files-toolbar {
    gap: 8px;
  }
}

@media (max-width: 640px) {
  .files-layout {
    padding: 10px;
    gap: 10px;
  }

  .files-content {
    padding: 14px;
  }

  .section-heading--files {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }

  .section-heading--files h2 {
    font-size: 18px;
  }

  .search-box {
    min-width: 0;
    width: 100%;
  }

  .toolbar-upload-button {
    min-height: 42px;
    font-size: 14px;
    padding: 0 14px;
  }

  .toolbar-upload-button span {
    font-size: 16px;
  }

  .view-toggle button {
    min-height: 32px;
    padding: 0 10px;
    font-size: 12px;
  }

  .bulk-actions-panel {
    flex-direction: column;
    align-items: stretch;
    gap: 10px;
    padding: 10px;
  }

  .bulk-actions-panel__buttons {
    justify-content: stretch;
  }

  .bulk-actions-panel__buttons > * {
    flex: 1;
  }

  .upload-locked-note {
    padding: 14px;
    font-size: 13px;
  }
}

@media (max-width: 380px) {
  .files-content {
    padding: 10px;
  }

  .section-heading--files h2 {
    font-size: 16px;
  }

  .toolbar-upload-button {
    min-height: 38px;
    font-size: 13px;
    padding: 0 10px;
  }

  .bulk-actions-panel {
    padding: 8px;
  }
}
</style>
