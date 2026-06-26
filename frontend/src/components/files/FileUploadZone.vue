<script setup lang="ts">
import { ref } from 'vue'
import { useFilesStore } from '@/shared/stores/files.store'

const filesStore = useFilesStore()
const isDragging = ref(false)
const inputRef = ref<HTMLInputElement | null>(null)

function addFiles(fileList: FileList | null) {
  if (!fileList?.length) return
  filesStore.addFiles(Array.from(fileList))
}

function onDrop(event: DragEvent) {
  isDragging.value = false
  addFiles(event.dataTransfer?.files ?? null)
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
      accept=".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.md,.csv"
      @change="addFiles(($event.target as HTMLInputElement).files)"
    />
    <div class="upload-zone__icon">＋</div>
    <div>
      <h3>Добавить документы</h3>
      <p>Перетащите PDF, Word, Excel, PowerPoint или TXT-файлы сюда.</p>
    </div>
    <button class="secondary-button" @click="inputRef?.click()">Выбрать файлы</button>
  </section>
</template>
