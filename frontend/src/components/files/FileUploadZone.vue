<script setup lang="ts">
import { ref } from 'vue'

const emit = defineEmits<{
  'choose-files': []
  'files-selected': [files: File[]]
}>()

const isDragging = ref(false)

async function onDrop(event: DragEvent) {
  isDragging.value = false
  const files = Array.from(event.dataTransfer?.files ?? [])
  if (files.length) emit('files-selected', files)
}

function chooseFiles() {
  emit('choose-files')
}
</script>

<template>
  <section
    class="upload-zone"
    :class="{ 'upload-zone--dragging': isDragging }"
    role="button"
    tabindex="0"
    @click="chooseFiles"
    @keydown.enter.prevent="chooseFiles"
    @keydown.space.prevent="chooseFiles"
    @dragenter.prevent="isDragging = true"
    @dragover.prevent="isDragging = true"
    @dragleave.prevent="isDragging = false"
    @drop.prevent="onDrop"
  >
    <div class="upload-zone__icon">⇣</div>
    <div>
      <h3>Перетащите документы сюда</h3>
      <p>
        Можно кликнуть по всей области или перетащить сюда PDF, Word, Excel, PowerPoint, TXT и изображения.
        Перед загрузкой можно настроить доступ к каждому файлу.
      </p>
    </div>
  </section>
</template>
