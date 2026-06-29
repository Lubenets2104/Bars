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
</script>

<template>
  <section class="file-list" :class="{ 'file-list--grid': filesStore.viewMode === 'grid' }">
    <template v-if="filesStore.viewMode === 'list'">
      <div class="file-list__head">
        <span>Документ</span>
        <span>Формат</span>
        <span>Доступ</span>
        <span>Размер</span>
        <span>Статус</span>
        <span>Дата</span>
      </div>

      <a
        v-for="file in filesStore.filteredFiles"
        :key="file.id"
        class="file-row"
        :href="viewerHref(file.id)"
        :title="`${file.name}. Средний клик откроет файл в новой вкладке.`"
        @click.prevent="filesStore.selectFile(file.id)"
      >
        <span class="file-name-cell">
          <span class="file-icon" :class="`file-icon--${file.kind}`">
            {{ detectFileType(file.name, file.mimeType).icon }}
          </span>
          <span>
            <strong>{{ file.name }}</strong>
            <small>{{ file.description }}</small>
          </span>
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
        <span>
          <mark class="status-pill" :class="`status-pill--${file.status}`">
            {{ statusLabel(file.status) }}
          </mark>
        </span>
        <span>{{ formatDate(file.uploadedAt) }}</span>
      </a>
    </template>

    <template v-else>
      <a
        v-for="file in filesStore.filteredFiles"
        :key="file.id"
        class="file-card"
        :href="viewerHref(file.id)"
        :title="`${file.name}. Средний клик откроет файл в новой вкладке.`"
        @click.prevent="filesStore.selectFile(file.id)"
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
      </a>
    </template>

    <div v-if="!filesStore.filteredFiles.length" class="empty-state">
      <h3>Файлы не найдены</h3>
      <p>Попробуйте сменить папку, очистить поиск или загрузить новый документ.</p>
    </div>
  </section>
</template>
