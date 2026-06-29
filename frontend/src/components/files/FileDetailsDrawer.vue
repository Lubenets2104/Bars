<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/shared/stores/auth.store'
import { useFilesStore } from '@/shared/stores/files.store'
import { detectFileType } from '@/shared/utils/fileTypes'
import { accessLabel, formatDate, formatFileSize, scopeLabel } from '@/shared/utils/format'
import type { AccessLevel } from '@/shared/types'

const router = useRouter()
const authStore = useAuthStore()
const filesStore = useFilesStore()
const selectedColleague = ref('')
const draftAccess = ref<AccessLevel>('private')
const draftSharedWith = ref<string[]>([])
const draftSharedWithIds = ref<string[]>([])
const isSavingPermissions = ref(false)
const file = computed(() => filesStore.selectedFile)
const meta = computed(() => file.value ? detectFileType(file.value.name, file.value.mimeType) : null)
const isSuperAdmin = computed(() => authStore.user?.role === 'super_admin')
const canManageFile = computed(() => Boolean(file.value && (file.value.ownerId === authStore.userId || isSuperAdmin.value)))

const accessOptions = computed<{ value: AccessLevel; label: string; hint: string; disabled?: boolean }[]>(() => [
  { value: 'private', label: 'Только я', hint: 'виден только владельцу' },
  { value: 'shared', label: 'По списку', hint: 'доступ конкретным коллегам' },
  {
    value: 'company',
    label: 'Компания',
    hint: isSuperAdmin.value ? 'публикация в общей базе знаний' : 'доступно только главному администратору базы знаний',
    disabled: !isSuperAdmin.value,
  },
])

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

const indexButtonLabel = computed(() => {
  if (!file.value) return 'Индексировать'
  if (file.value.status === 'processing') return 'Индексируется...'
  if (file.value.status === 'ready') return 'Переиндексировать'
  return 'Индексировать'
})

const isIndexing = computed(() => file.value?.status === 'processing')
const normalizedDraftAccess = computed<AccessLevel>(() => (
  draftAccess.value === 'shared' && !draftSharedWithIds.value.length && !draftSharedWith.value.length
    ? 'private'
    : draftAccess.value
))
const hasPermissionChanges = computed(() => {
  if (!file.value) return false
  const currentIds = [...(file.value.sharedWithIds ?? [])].sort().join('|')
  const draftIds = [...draftSharedWithIds.value].sort().join('|')
  const currentNames = [...file.value.sharedWith].sort().join('|')
  const draftNames = [...draftSharedWith.value].sort().join('|')
  return normalizedDraftAccess.value !== file.value.access || currentIds !== draftIds || currentNames !== draftNames
})

watch(
  file,
  async (nextFile) => {
    selectedColleague.value = filesStore.colleagues[0]?.name ?? ''
    if (nextFile) {
      draftAccess.value = nextFile.access
      draftSharedWith.value = [...nextFile.sharedWith]
      draftSharedWithIds.value = [...(nextFile.sharedWithIds ?? [])]
    }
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

function updateDraftAccess(access: AccessLevel) {
  if (!canManageFile.value) return
  draftAccess.value = access
  if (access !== 'shared') {
    draftSharedWith.value = []
    draftSharedWithIds.value = []
  }
}

function addColleague() {
  if (!canManageFile.value || !selectedColleague.value) return
  const colleague = filesStore.colleagues.find((item) => item.name === selectedColleague.value)
  draftAccess.value = 'shared'
  if (!draftSharedWith.value.includes(selectedColleague.value)) draftSharedWith.value.push(selectedColleague.value)
  if (colleague?.id && !draftSharedWithIds.value.includes(colleague.id)) draftSharedWithIds.value.push(colleague.id)
}

function removeDraftColleague(person: string) {
  const colleague = filesStore.colleagues.find((item) => item.name === person)
  draftSharedWith.value = draftSharedWith.value.filter((item) => item !== person)
  if (colleague?.id) draftSharedWithIds.value = draftSharedWithIds.value.filter((id) => id !== colleague.id)
}

async function savePermissions() {
  if (!file.value || !canManageFile.value || !hasPermissionChanges.value) return
  isSavingPermissions.value = true
  await filesStore.savePermissions(file.value.id, normalizedDraftAccess.value, draftSharedWith.value, draftSharedWithIds.value)
  isSavingPermissions.value = false
}

function resetDraft() {
  if (!file.value) return
  draftAccess.value = file.value.access
  draftSharedWith.value = [...file.value.sharedWith]
  draftSharedWithIds.value = [...(file.value.sharedWithIds ?? [])]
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

      <p v-if="file.status === 'uploaded'" class="preview-note preview-note--warning">
        Файл сохранён, но ещё не готов к полноценному AI-поиску. Нажмите «Индексировать», когда модель подключена.
      </p>

      <section class="details-grid">
        <div>
          <span>Раздел</span>
          <strong>{{ scopeLabel(file.scope) }}</strong>
        </div>
        <div>
          <span>Автор</span>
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
            :class="{ 'access-option--active': draftAccess === option.value }"
            :disabled="!canManageFile || option.disabled"
            :title="option.hint"
            @click="updateDraftAccess(option.value)"
          >
            <strong>{{ option.label }}</strong>
            <small>{{ option.hint }}</small>
          </button>
        </div>

        <p v-if="!canManageFile" class="muted-note">
          Вы можете читать этот документ, но права доступа редактирует только автор или суперадминистратор.
        </p>

        <template v-if="draftAccess === 'company'">
          <p class="muted-note">
            После сохранения документ попадёт в общую базу знаний и будет доступен всей компании.
          </p>
        </template>

        <template v-else-if="draftAccess === 'shared'">
          <div class="share-box-drawer">
            <select v-model="selectedColleague" :disabled="!canManageFile">
              <option
                v-for="colleague in filesStore.colleagues"
                :key="colleague.id"
                :value="colleague.name"
              >
                {{ colleague.name }} · {{ colleague.department }}
              </option>
            </select>
            <button class="secondary-button" :disabled="!canManageFile" @click="addColleague">Добавить</button>
          </div>

          <div v-if="draftSharedWith.length" class="shared-list">
            <span
              v-for="person in draftSharedWith"
              :key="person"
            >
              {{ person }}
              <button :disabled="!canManageFile" @click="removeDraftColleague(person)">×</button>
            </span>
          </div>
          <p v-else class="muted-note">
            Список пуст. Если сохранить в таком виде, документ останется личным.
          </p>
        </template>

        <template v-else>
          <p class="muted-note">Документ останется личным и будет виден только автору.</p>
        </template>

        <div v-if="canManageFile" class="permissions-save-row">
          <span v-if="hasPermissionChanges">Есть несохранённые изменения прав доступа.</span>
          <span v-else>Права доступа сохранены.</span>
          <div>
            <button class="secondary-button" :disabled="!hasPermissionChanges || isSavingPermissions" @click="resetDraft">Отменить</button>
            <button class="primary-button" :disabled="!hasPermissionChanges || isSavingPermissions" @click="savePermissions">
              {{ isSavingPermissions ? 'Сохраняем...' : 'Сохранить' }}
            </button>
          </div>
        </div>
      </section>

      <section class="drawer-actions">
        <button class="primary-button" :disabled="isIndexing" @click="filesStore.indexFile(file.id)">{{ indexButtonLabel }}</button>
        <button v-if="canPrint" class="secondary-button" @click="printFile">Печать</button>
        <a
          v-if="canDownload"
          class="secondary-button link-button"
          :href="file.url"
          :download="file.name"
        >{{ downloadLabel }}</a>
        <button class="secondary-button" @click="shareFile">Скопировать ссылку</button>
        <button v-if="canManageFile" class="danger-button" @click="filesStore.deleteFile(file.id)">Удалить</button>
      </section>
    </template>
  </aside>
</template>
