<script setup lang="ts">
import { computed, onMounted, watch } from 'vue'
import { useRoute, RouterLink } from 'vue-router'
import { useFilesStore } from '@/shared/stores/files.store'
import { detectFileType } from '@/shared/utils/fileTypes'
import { accessLabel, formatDate, formatFileSize, scopeLabel } from '@/shared/utils/format'

const route = useRoute()
const filesStore = useFilesStore()
const fileId = computed(() => String(route.params.id ?? ''))
const file = computed(() => filesStore.files.find((item) => item.id === fileId.value) ?? null)
const meta = computed(() => file.value ? detectFileType(file.value.name, file.value.mimeType) : null)

const previewUrl = computed(() => {
  if (!file.value) return ''
  if (['pdf', 'image'].includes(file.value.kind)) return file.value.url ?? ''
  if (file.value.previewUrl) return file.value.previewUrl
  return ''
})

const canPrint = computed(() => Boolean(file.value && (previewUrl.value || file.value.textContent)))
const canDownload = computed(() => Boolean(file.value?.url))
const downloadLabel = computed(() => {
  if (!file.value) return 'Скачать'
  const ext = file.value.extension?.toUpperCase()
  return ext && ext !== 'UNKNOWN' ? `Скачать ${ext}` : 'Скачать файл'
})

async function ensureTextPreview() {
  if (file.value?.kind === 'text' && !file.value.textContent) {
    await filesStore.ensureTextContent(file.value.id)
  }
}

onMounted(async () => {
  if (!filesStore.files.length) await filesStore.loadInitialData()
  await ensureTextPreview()
})

watch(fileId, ensureTextPreview)
watch(file, ensureTextPreview)

function printFile() {
  if (!canPrint.value) return
  window.print()
}
</script>

<template>
  <main class="standalone-viewer">
    <header class="standalone-viewer__header">
      <div>
        <p class="eyebrow">Просмотр файла</p>
        <h1>{{ file?.name ?? 'Файл не найден' }}</h1>
        <p v-if="file && meta">
          {{ meta.label }} · {{ formatFileSize(file.size) }} · {{ scopeLabel(file.scope) }} · {{ accessLabel(file.access) }}
        </p>
      </div>
      <div class="standalone-viewer__actions">
        <RouterLink class="secondary-button link-button" to="/">Вернуться к OnboardAI</RouterLink>
        <button v-if="file && canPrint" class="secondary-button" @click="printFile">Печать</button>
        <a
          v-if="file && canDownload"
          class="primary-button link-button"
          :href="file.url"
          :download="file.name"
        >{{ downloadLabel }}</a>
      </div>
    </header>

    <section v-if="file && meta" class="standalone-viewer__meta">
      <span>Владелец: <strong>{{ file.owner }}</strong></span>
      <span>Загружен: <strong>{{ formatDate(file.uploadedAt) }}</strong></span>
      <span>Папка: <strong>{{ file.folderId }}</strong></span>
    </section>

    <section class="standalone-viewer__body">
      <template v-if="file && meta">
        <pre
          v-if="file.kind === 'text' && file.textContent"
          class="text-preview text-preview--full"
        >{{ file.textContent }}</pre>
        <div v-else-if="file.kind === 'text'" class="preview-placeholder">
          <div class="preview-placeholder__icon">TXT</div>
          <h3>Текст загружается</h3>
          <p>Если содержимое не появилось, скачайте файл и откройте его локально.</p>
        </div>
        <iframe
          v-else-if="previewUrl && file.kind !== 'image'"
          :src="previewUrl"
          title="File preview"
        />
        <img
          v-else-if="file.kind === 'image' && previewUrl"
          :src="previewUrl"
          :alt="file.name"
        />
        <div v-else class="preview-placeholder">
          <div class="preview-placeholder__icon">{{ meta.icon }}</div>
          <h3>{{ meta.label }}</h3>
          <p>{{ meta.preview }}</p>
        </div>
      </template>

      <div v-else class="preview-placeholder">
        <div class="preview-placeholder__icon">?</div>
        <h3>Файл не найден</h3>
        <p>
          Он мог быть удалён, доступен только в текущей вкладке или ещё не сохранён через backend-хранилище.
        </p>
      </div>
    </section>
  </main>
</template>
