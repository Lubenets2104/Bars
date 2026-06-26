<script setup lang="ts">
import { useFilesStore } from '@/shared/stores/files.store'
import { detectFileType, isBusinessDocument } from '@/shared/utils/fileTypes'
import { formatDate, formatFileSize, statusLabel } from '@/shared/utils/format'

const filesStore = useFilesStore()
</script>

<template>
  <section class="file-list">
    <div class="file-list__head">
      <span>Документ</span>
      <span>Формат</span>
      <span>Размер</span>
      <span>Статус</span>
      <span>Дата</span>
    </div>

    <button
      v-for="file in filesStore.filteredFiles"
      :key="file.id"
      class="file-row"
      @click="filesStore.selectFile(file.id)"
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
      <span>{{ formatFileSize(file.size) }}</span>
      <span>
        <mark class="status-pill" :class="`status-pill--${file.status}`">
          {{ statusLabel(file.status) }}
        </mark>
      </span>
      <span>{{ formatDate(file.uploadedAt) }}</span>
    </button>

    <div v-if="!filesStore.filteredFiles.length" class="empty-state">
      <h3>Файлы не найдены</h3>
      <p>Попробуйте сменить папку, очистить поиск или загрузить новый документ.</p>
    </div>
  </section>
</template>
