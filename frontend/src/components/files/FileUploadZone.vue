<script setup lang="ts">
import { ref } from 'vue'
import { useFilesStore } from '@/shared/stores/files.store'

const filesStore = useFilesStore()
const isDragging = ref(false)
const isUploading = ref(false)
const inputRef = ref<HTMLInputElement | null>(null)

async function addFiles(fileList: FileList | null) {
  if (!fileList?.length) return

  isUploading.value = true
  await filesStore.addFiles(Array.from(fileList))
  isUploading.value = false

  if (inputRef.value) inputRef.value.value = ''
}

async function onDrop(event: DragEvent) {
  isDragging.value = false
  await addFiles(event.dataTransfer?.files ?? null)
}
</script>

<template>
  <section
    class="upload-zone"
    :class="{ 'upload-zone--dragging': isDragging }"
    @dragenter.prevent="isDragging = true"
    @dragover.prevent="isDragging = true"
    @dragleave.prevent="isDragging = false"
    @drop.prevent="onDrop"
  >
    <input
      ref="inputRef"
      type="file"
      multiple
      hidden
      accept=".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.md,.csv,.png,.jpg,.jpeg"
      @change="addFiles(($event.target as HTMLInputElement).files)"
    />
    <div class="upload-zone__icon">＋</div>
    <div>
      <h3>Добавить документы</h3>
      <p>
        Перетащите PDF, Word, Excel, PowerPoint или TXT-файлы сюда.
        Новые файлы попадут в активный раздел и частично сохранятся в localStorage.
      </p>
    </div>
    <button class="secondary-button" :disabled="isUploading" @click="inputRef?.click()">
      {{ isUploading ? 'Добавление...' : 'Выбрать файлы' }}
    </button>
  </section>
</template>
