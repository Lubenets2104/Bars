<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useFilesStore } from '@/shared/stores/files.store'
import { detectFileType } from '@/shared/utils/fileTypes'
import { accessLabel, formatDate, formatFileSize, scopeLabel } from '@/shared/utils/format'
import type { AccessLevel } from '@/shared/types'

const router = useRouter()
const filesStore = useFilesStore()
const selectedColleague = ref('')
const file = computed(() => filesStore.selectedFile)
const meta = computed(() => file.value ? detectFileType(file.value.name, file.value.mimeType) : null)
const accessOptions: { value: AccessLevel; label: string; hint: string }[] = [
  { value: 'private', label: 'Только я', hint: 'виден только владельцу' },
  { value: 'shared', label: 'По списку', hint: 'доступ конкретным коллегам' },
  { value: 'company', label: 'Компания', hint: 'общий доступ для базы знаний' },
]

const canPreviewInApp = computed(() => {
  if (!file.value) return false
  return Boolean(file.value.textContent || file.value.previewUrl || ['pdf', 'image', 'text'].includes(file.value.kind) && file.value.url)
})

const canPrint = computed(() => Boolean(canPreviewInApp.value && ['pdf', 'image', 'text', 'word', 'excel'].includes(file.value?.kind ?? '')))
const canDownload = computed(() => Boolean(file.value?.url))
const viewerHref = computed(() => file.value ? router.resolve({ name: 'file-viewer', params: { id: file.value.id } }).href : '#')

const inlinePreviewUrl = computed(() => {
  if (!file.value) return ''
  if (['pdf', 'image'].includes(file.value.kind)) return file.value.url ?? ''
  if (file.value.previewUrl) return file.value.previewUrl
  return ''
})

const downloadLabel = computed(() => {
  if (!file.value) return 'Скачать'
  const ext = file.value.extension?.toUpperCase()
  return ext && ext !== 'UNKNOWN' ? `Скачать ${ext}` : 'Скачать файл'
})

watch(
  file,
  async (nextFile) => {
    selectedColleague.value = filesStore.colleagues[0]?.name ?? ''
    if (nextFile?.kind === 'text' && !nextFile.textContent) {
      await filesStore.ensureTextContent(nextFile.id)
    }
  },
  { immediate: true },
)

async function shareFile() {
  if (!file.value) return

  const shareText = `Документ из OnboardAI: ${file.value.name}`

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
  if (!canPreviewInApp.value) return
  const printWindow = window.open(viewerHref.value, '_blank')
  printWindow?.focus()
}

function updateAccess(access: AccessLevel) {
  if (!file.value) return
  filesStore.updateAccess(file.value.id, access)
}

function addColleague() {
  if (!file.value || !selectedColleague.value) return
  filesStore.shareWithColleague(file.value.id, selectedColleague.value)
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

      <a
        v-if="canPreviewInApp"
        class="preview-card preview-card--clickable"
        :class="{ 'preview-card--document': inlinePreviewUrl && file.kind !== 'image' }"
        :href="viewerHref"
        title="Развернуть просмотр. Средний клик откроет просмотр в новой вкладке."
      >
        <pre
          v-if="file.kind === 'text' && file.textContent"
          class="text-preview text-preview--compact"
        >{{ file.textContent }}</pre>
        <div v-else-if="file.kind === 'text'" class="preview-placeholder">
          <div class="preview-placeholder__icon">TXT</div>
          <h3>Текст загружается</h3>
          <p>Если файл большой или временный, откройте полный просмотр.</p>
        </div>
        <iframe
          v-else-if="inlinePreviewUrl && file.kind !== 'image'"
          :src="inlinePreviewUrl"
          title="File preview"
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
        <span class="preview-card__hint">Развернуть</span>
      </a>

      <div
        v-else
        class="preview-card"
        :class="{ 'preview-card--document': inlinePreviewUrl && file.kind !== 'image' }"
      >
        <div class="preview-placeholder">
          <div class="preview-placeholder__icon">{{ meta.icon }}</div>
          <h3>{{ meta.label }}</h3>
          <p>{{ meta.preview }}</p>
        </div>
      </div>

      <p v-if="file.kind === 'word' || file.kind === 'excel'" class="preview-note">
        Для Word/Excel в прототипе показывается HTML-превью. Исходный файл доступен через «Скачать».
      </p>

      <section class="details-grid">
        <div>
          <span>Раздел</span>
          <strong>{{ scopeLabel(file.scope) }}</strong>
        </div>
        <div>
          <span>Владелец</span>
          <strong>{{ file.owner }}</strong>
        </div>
        <div>
          <span>Формат</span>
          <strong>{{ meta.label }}</strong>
        </div>
        <div>
          <span>Размер</span>
          <strong>{{ formatFileSize(file.size) }}</strong>
        </div>
        <div>
          <span>Загружен</span>
          <strong>{{ formatDate(file.uploadedAt) }}</strong>
        </div>
      </section>

      <section class="permissions-card">
        <div class="permissions-card__head">
          <div>
            <p class="eyebrow">Права доступа</p>
            <h3>{{ accessLabel(file.access) }}</h3>
          </div>
          <mark class="access-chip" :class="`access-chip--${file.access}`">
            {{ accessLabel(file.access) }}
          </mark>
        </div>

        <div class="access-options">
          <button
            v-for="option in accessOptions"
            :key="option.value"
            :class="{ 'access-option--active': file.access === option.value }"
            @click="updateAccess(option.value)"
          >
            <strong>{{ option.label }}</strong>
            <small>{{ option.hint }}</small>
          </button>
        </div>

        <template v-if="file.access === 'company'">
          <p class="muted-note">
            Документ доступен всей компании, поэтому отдельный список коллег не требуется.
          </p>
        </template>

        <template v-else>
          <div class="share-box-drawer">
            <select v-model="selectedColleague">
              <option
                v-for="colleague in filesStore.colleagues"
                :key="colleague.id"
                :value="colleague.name"
              >
                {{ colleague.name }} · {{ colleague.department }}
              </option>
            </select>
            <button class="secondary-button" @click="addColleague">Поделиться</button>
          </div>

          <div v-if="file.sharedWith.length" class="shared-list">
            <span
              v-for="person in file.sharedWith"
              :key="person"
            >
              {{ person }}
              <button @click="filesStore.unshareWithColleague(file.id, person)">×</button>
            </span>
          </div>
          <p v-else class="muted-note">Пока файл никому отдельно не расшарен.</p>
        </template>
      </section>

      <section class="drawer-actions">
        <button class="primary-button" @click="filesStore.markAsProcessing(file.id)">Индексировать</button>
        <button v-if="canPrint" class="secondary-button" @click="printFile">Печать</button>
        <a
          v-if="canDownload"
          class="secondary-button link-button"
          :href="file.url"
          :download="file.name"
        >{{ downloadLabel }}</a>
        <button class="secondary-button" @click="shareFile">Поделиться</button>
        <button class="danger-button" @click="filesStore.deleteFile(file.id)">Удалить</button>
      </section>
    </template>
  </aside>
</template>
