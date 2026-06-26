<script setup lang="ts">
import { computed } from 'vue'
import { useFilesStore } from '@/shared/stores/files.store'
import { detectFileType } from '@/shared/utils/fileTypes'
import { formatDate, formatFileSize, statusLabel } from '@/shared/utils/format'

const filesStore = useFilesStore()
const file = computed(() => filesStore.selectedFile)
const meta = computed(() => file.value ? detectFileType(file.value.name, file.value.mimeType) : null)

async function shareFile() {
  if (!file.value) return

  const shareText = `Документ из базы знаний OnboardAI: ${file.value.name}`

  if (navigator.share) {
    await navigator.share({
      title: file.value.name,
      text: shareText,
      url: file.value.url ?? window.location.href,
    })
    return
  }

  await navigator.clipboard.writeText(file.value.url ?? shareText)
  alert('Ссылка или название файла скопированы в буфер обмена')
}

function printFile() {
  if (!file.value?.url) {
    window.print()
    return
  }

  const printWindow = window.open(file.value.url, '_blank')
  printWindow?.focus()
}
</script>

<template>
  <div v-if="file" class="drawer-backdrop" @click="filesStore.closePreview()" />

  <aside class="file-drawer" :class="{ 'file-drawer--open': file }">
    <template v-if="file && meta">
      <header class="drawer-header">
        <div>
          <p class="eyebrow">Просмотр файла</p>
          <h2>{{ file.name }}</h2>
        </div>
        <button class="icon-button" @click="filesStore.closePreview()">×</button>
      </header>

      <section class="preview-card">
        <iframe
          v-if="file.kind === 'pdf' && file.url"
          :src="file.url"
          title="PDF preview"
        />
        <img
          v-else-if="file.kind === 'image' && file.url"
          :src="file.url"
          :alt="file.name"
        />
        <div v-else class="preview-placeholder">
          <div class="preview-placeholder__icon">{{ meta.icon }}</div>
          <h3>{{ meta.label }}</h3>
          <p>{{ meta.preview }}</p>
        </div>
      </section>

      <section class="details-grid">
        <div>
          <span>Формат</span>
          <strong>{{ meta.label }}</strong>
        </div>
        <div>
          <span>Расширение</span>
          <strong>.{{ file.extension }}</strong>
        </div>
        <div>
          <span>Размер</span>
          <strong>{{ formatFileSize(file.size) }}</strong>
        </div>
        <div>
          <span>Загружен</span>
          <strong>{{ formatDate(file.uploadedAt) }}</strong>
        </div>
        <div>
          <span>Статус</span>
          <strong>{{ statusLabel(file.status) }}</strong>
        </div>
        <div>
          <span>MIME</span>
          <strong>{{ file.mimeType }}</strong>
        </div>
      </section>

      <section class="drawer-actions">
        <button class="primary-button" @click="filesStore.markAsProcessing(file.id)">Индексировать</button>
        <button class="secondary-button" @click="printFile">Печать</button>
        <button class="secondary-button" @click="shareFile">Поделиться</button>
        <button class="danger-button" @click="filesStore.deleteFile(file.id)">Удалить</button>
      </section>
    </template>
  </aside>
</template>
