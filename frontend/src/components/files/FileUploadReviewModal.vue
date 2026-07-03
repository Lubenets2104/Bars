<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useFilesStore } from '@/shared/stores/files.store'
import { useAuthStore } from '@/shared/stores/auth.store'
import { detectFileType } from '@/shared/utils/fileTypes'
import { formatFileSize } from '@/shared/utils/format'
import type { AccessLevel, UploadFileSettings } from '@/shared/types'

const props = defineProps<{
  files: File[]
  isUploading?: boolean
}>()

const emit = defineEmits<{
  cancel: []
  confirm: [files: File[], settings: UploadFileSettings[]]
}>()

const filesStore = useFilesStore()
const authStore = useAuthStore()

type DraftAccess = UploadFileSettings & {
  selectedColleague: string
}

const localFiles = ref<File[]>([])
const drafts = reactive<DraftAccess[]>([])

const canPublishCompany = computed(() => authStore.user?.role === 'super_admin')
const accessOptions = computed<{ value: AccessLevel; label: string; hint: string; disabled?: boolean }[]>(() => [
  { value: 'private', label: 'Только я', hint: 'Файл будет виден только владельцу.' },
  { value: 'shared', label: 'По списку', hint: 'Файл увидят только выбранные коллеги, им придёт уведомление.' },
  {
    value: 'company',
    label: 'Компания',
    hint: canPublishCompany.value ? 'Файл попадёт в общую базу знаний.' : 'Публикация в общей базе доступна только главному администратору.',
    disabled: !canPublishCompany.value,
  },
])

const totalSize = computed(() => localFiles.value.reduce((sum, file) => sum + file.size, 0))

watch(
  () => props.files,
  (files) => {
    localFiles.value = [...files]
    drafts.splice(0, drafts.length)
    files.forEach(() => {
      drafts.push({
        access: 'private',
        sharedWith: [],
        sharedWithIds: [],
        selectedColleague: filesStore.colleagues[0]?.name ?? '',
      })
    })
  },
  { immediate: true },
)

function updateAccess(index: number, access: AccessLevel) {
  const draft = drafts[index]
  if (!draft) return
  if (access === 'company' && !canPublishCompany.value) return

  draft.access = access
  if (access !== 'shared') {
    draft.sharedWith = []
    draft.sharedWithIds = []
  }
}

function addColleague(index: number) {
  const draft = drafts[index]
  if (!draft?.selectedColleague) return

  draft.access = 'shared'
  if (!draft.sharedWith.includes(draft.selectedColleague)) {
    draft.sharedWith.push(draft.selectedColleague)
  }

  const colleague = filesStore.colleagues.find((item) => item.name === draft.selectedColleague)
  if (colleague && !draft.sharedWithIds?.includes(colleague.id)) {
    draft.sharedWithIds = [...(draft.sharedWithIds ?? []), colleague.id]
  }
}

function removeColleague(index: number, colleague: string) {
  const draft = drafts[index]
  if (!draft) return

  draft.sharedWith = draft.sharedWith.filter((person) => person !== colleague)
  const removed = filesStore.colleagues.find((item) => item.name === colleague)
  if (removed) draft.sharedWithIds = (draft.sharedWithIds ?? []).filter((id) => id !== removed.id)
}

function removeFile(index: number) {
  localFiles.value.splice(index, 1)
  drafts.splice(index, 1)

  if (!localFiles.value.length) emit('cancel')
}

function confirmUpload() {
  emit(
    'confirm',
    localFiles.value,
    drafts.map(({ access, sharedWith, sharedWithIds }) => {
      const normalizedAccess: AccessLevel = access === 'shared' && !sharedWith.length && !(sharedWithIds ?? []).length
        ? 'private'
        : access
      return {
        access: normalizedAccess,
        sharedWith: normalizedAccess === 'shared' ? sharedWith : [],
        sharedWithIds: normalizedAccess === 'shared' ? sharedWithIds : [],
        scope: normalizedAccess === 'company' ? 'common' : 'personal',
      }
    }),
  )
}
</script>

<template>
  <section class="upload-review-backdrop" role="dialog" aria-modal="true">
    <div class="upload-review-modal">
      <header class="upload-review-modal__header">
        <div>
          <p class="eyebrow">Загрузка документов</p>
          <h2>Проверьте файлы и доступ</h2>
          <p>
            По умолчанию новые файлы попадают в личные документы. Для каждого файла можно сразу выбрать,
            кто его увидит.
          </p>
        </div>
        <button class="icon-button" :disabled="isUploading" @click="emit('cancel')">×</button>
      </header>

      <div class="upload-review-summary">
        <span>{{ localFiles.length }} файл(ов)</span>
        <span>{{ formatFileSize(totalSize) }}</span>
        <span>Раздел: Личные файлы</span>
        <span>Автор: {{ authStore.user?.name ?? 'Стажёр' }}</span>
      </div>

      <div class="upload-review-list">
        <article
          v-for="(rawFile, index) in localFiles"
          :key="`${rawFile.name}-${rawFile.size}-${index}`"
          class="upload-review-item"
        >
          <div class="upload-review-item__head">
            <span class="file-icon" :class="`file-icon--${detectFileType(rawFile.name, rawFile.type).kind}`">
              {{ detectFileType(rawFile.name, rawFile.type).icon }}
            </span>
            <div>
              <strong>{{ rawFile.name }}</strong>
              <small>
                {{ detectFileType(rawFile.name, rawFile.type).label }} · {{ formatFileSize(rawFile.size) }}
              </small>
            </div>
            <button class="icon-button icon-button--small" :disabled="isUploading" @click="removeFile(index)">×</button>
          </div>

          <div class="upload-review-access">
            <button
              v-for="option in accessOptions"
              :key="option.value"
              class="upload-access-button"
              :class="{ 'upload-access-button--active': drafts[index]?.access === option.value }"
              :disabled="isUploading || option.disabled"
              :title="option.hint"
              @click="updateAccess(index, option.value)"
            >
              <span>{{ option.label }}</span>
              <span
                v-if="option.value !== 'private'"
                class="info-dot"
                :title="option.hint"
                :aria-label="option.hint"
              >i</span>
            </button>
          </div>

          <div v-if="drafts[index]?.access === 'shared'" class="share-box-drawer upload-review-share">
            <select v-model="drafts[index].selectedColleague" :disabled="isUploading">
              <option
                v-for="colleague in filesStore.colleagues"
                :key="colleague.id"
                :value="colleague.name"
              >
                {{ colleague.name }} · {{ colleague.department }}
              </option>
            </select>
            <button class="secondary-button" :disabled="isUploading" @click="addColleague(index)">Добавить</button>
          </div>

          <div v-if="drafts[index]?.sharedWith.length" class="shared-list upload-review-shared-list">
            <span v-for="person in drafts[index].sharedWith" :key="person">
              {{ person }}
              <button :disabled="isUploading" @click="removeColleague(index, person)">×</button>
            </span>
          </div>

          <p v-if="drafts[index]?.access === 'company'" class="muted-note">
            Файл будет доступен всей компании. Отдельный список коллег не требуется.
          </p>
        </article>
      </div>

      <footer class="upload-review-modal__footer">
        <p class="muted-note">
          Если выбрать «По списку», получателям придёт уведомление. Если список пустой, файл останется личным.
        </p>
        <div>
          <button class="secondary-button" :disabled="isUploading" @click="emit('cancel')">Отмена</button>
          <button class="primary-button" :disabled="isUploading" @click="confirmUpload">
            {{ isUploading ? 'Загружаем...' : 'Загрузить' }}
          </button>
        </div>
      </footer>
    </div>
  </section>
</template>
