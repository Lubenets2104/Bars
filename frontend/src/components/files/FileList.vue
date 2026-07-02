<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useFilesStore } from '@/shared/stores/files.store'
import { detectFileType, isBusinessDocument } from '@/shared/utils/fileTypes'
import { accessLabel, formatDate, formatFileSize, statusLabel } from '@/shared/utils/format'

const router = useRouter()
const filesStore = useFilesStore()

function viewerHref(fileId: string) {
  return router.resolve({ name: 'file-viewer', params: { id: fileId } }).href
}

function handleFileClick(fileId: string) {
  if (filesStore.isSelectionMode) {
    filesStore.toggleFileSelection(fileId)
    return
  }
  filesStore.selectFile(fileId)
}
</script>

<template>
  <section
    class="file-list"
    :class="{
      'file-list--grid': filesStore.viewMode === 'grid',
      'file-list--selecting': filesStore.isSelectionMode,
    }"
  >
    <template v-if="filesStore.viewMode === 'list'">
      <div class="file-list__head">
        <span v-if="filesStore.isSelectionMode" class="selection-head">✓</span>
        <span>Документ</span>
        <span>Автор</span>
        <span>Формат</span>
        <span>Доступ</span>
        <span>Размер</span>
        <span>Дата</span>
      </div>

      <a
        v-for="file in filesStore.filteredFiles"
        :key="file.id"
        class="file-row"
        :class="{ 'file-row--selected': filesStore.selectedFileIds.includes(file.id) }"
        :href="viewerHref(file.id)"
        :title="filesStore.isSelectionMode ? `${file.name}. Нажмите, чтобы выбрать файл.` : `${file.name}. Средний клик откроет файл в новой вкладке.`"
        @click.prevent="handleFileClick(file.id)"
      >
        <span v-if="filesStore.isSelectionMode" class="selection-cell" @click.stop>
          <input
            type="checkbox"
            :checked="filesStore.selectedFileIds.includes(file.id)"
            :aria-label="`Выбрать файл ${file.name}`"
            @change="filesStore.toggleFileSelection(file.id)"
          />
        </span>
        <span class="file-name-cell">
          <span class="file-icon" :class="`file-icon--${file.kind}`">
            {{ detectFileType(file.name, file.mimeType).icon }}
          </span>
          <span>
            <strong>{{ file.name }}</strong>
            <small>{{ file.description }}</small>
          </span>
        </span>
        <span class="file-author-cell">
          <strong>{{ file.owner }}</strong>
          <small>загрузил файл</small>
        </span>
        <span>
          {{ detectFileType(file.name, file.mimeType).label }}
          <small v-if="!isBusinessDocument(file.kind)" class="warning-text">не для RAG</small>
        </span>
        <span>
          <mark class="access-chip" :class="`access-chip--${file.access}`">
            {{ accessLabel(file.access) }}
          </mark>
        </span>
        <span>{{ formatFileSize(file.size) }}</span>
        <span>{{ formatDate(file.uploadedAt) }}</span>
      </a>
    </template>

    <template v-else>
      <a
        v-for="file in filesStore.filteredFiles"
        :key="file.id"
        class="file-card"
        :class="{ 'file-card--selected': filesStore.selectedFileIds.includes(file.id) }"
        :href="viewerHref(file.id)"
        :title="filesStore.isSelectionMode ? `${file.name}. Нажмите, чтобы выбрать файл.` : `${file.name}. Средний клик откроет файл в новой вкладке.`"
        @click.prevent="handleFileClick(file.id)"
      >
        <span class="file-card__top">
          <span class="file-icon" :class="`file-icon--${file.kind}`">
            {{ detectFileType(file.name, file.mimeType).icon }}
          </span>
          <mark class="access-chip" :class="`access-chip--${file.access}`">
            {{ accessLabel(file.access) }}
          </mark>
        </span>
        <strong>{{ file.name }}</strong>
        <small>{{ file.description }}</small>
        <span class="file-card__meta file-card__author">
          <span>Автор</span>
          <strong>{{ file.owner }}</strong>
        </span>
        <span class="file-card__meta">
          <span>{{ formatFileSize(file.size) }}</span>
          <span>{{ formatDate(file.uploadedAt) }}</span>
        </span>
        <span class="file-card__bottom">
          <mark class="status-pill" :class="`status-pill--${file.status}`">
            {{ statusLabel(file.status) }}
          </mark>
          <span>{{ detectFileType(file.name, file.mimeType).label }}</span>
        </span>
        <label v-if="filesStore.isSelectionMode" class="file-card__checkbox" @click.stop>
          <input
            type="checkbox"
            :checked="filesStore.selectedFileIds.includes(file.id)"
            :aria-label="`Выбрать файл ${file.name}`"
            @change="filesStore.toggleFileSelection(file.id)"
          />
          <span>Выбрать</span>
        </label>
      </a>
    </template>

    <div v-if="!filesStore.filteredFiles.length" class="empty-state">
      <h3>Файлы не найдены</h3>
      <p>Попробуйте сменить папку, очистить поиск или загрузить новый документ.</p>
    </div>
  </section>
</template>
