<script setup lang="ts">
import { computed } from 'vue'
import { useFilesStore } from '@/shared/stores/files.store'

const filesStore = useFilesStore()
const rootFolders = computed(() => filesStore.folders.filter((folder) => folder.parentId === 'root'))

function countFiles(folderId: string) {
  return filesStore.files.filter((file) => file.folderId === folderId).length
}
</script>

<template>
  <aside class="file-tree">
    <button
      class="tree-root"
      :class="{ 'tree-root--active': filesStore.activeFolderId === 'root' }"
      @click="filesStore.setActiveFolder('root')"
    >
      <span>⌂</span>
      Все документы
      <strong>{{ filesStore.files.length }}</strong>
    </button>

    <div class="tree-section-title">Папки</div>

    <button
      v-for="folder in rootFolders"
      :key="folder.id"
      class="tree-item"
      :class="{ 'tree-item--active': filesStore.activeFolderId === folder.id }"
      @click="filesStore.setActiveFolder(folder.id)"
    >
      <span class="folder-icon">▰</span>
      <span>{{ folder.name }}</span>
      <strong>{{ countFiles(folder.id) }}</strong>
    </button>
  </aside>
</template>
