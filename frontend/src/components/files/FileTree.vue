<script setup lang="ts">
import { computed } from 'vue'
import { useFilesStore } from '@/shared/stores/files.store'
import type { FileScope } from '@/shared/types'

const filesStore = useFilesStore()
const scopeFolders = computed(() => filesStore.scopeFolders)

const scopes: { id: FileScope; label: string; hint: string }[] = [
  { id: 'common', label: 'Общая база', hint: 'регламенты компании' },
  { id: 'personal', label: 'Личные файлы', hint: 'доступы можно менять' },
]

function countFiles(folderId: string) {
  return filesStore.files.filter((file) => file.folderId === folderId && file.scope === filesStore.activeScope).length
}

function countScope(scope: FileScope) {
  return filesStore.files.filter((file) => file.scope === scope).length
}
</script>

<template>
  <aside class="file-tree">
    <div class="tree-section-title tree-section-title--first">Раздел</div>

    <button
      v-for="scope in scopes"
      :key="scope.id"
      class="scope-button"
      :class="{ 'scope-button--active': filesStore.activeScope === scope.id }"
      @click="filesStore.setActiveScope(scope.id)"
    >
      <span>
        <strong>{{ scope.label }}</strong>
        <small>{{ scope.hint }}</small>
      </span>
      <b>{{ countScope(scope.id) }}</b>
    </button>

    <button
      class="tree-root"
      :class="{ 'tree-root--active': filesStore.activeFolderId === 'all' }"
      @click="filesStore.setActiveFolder('all')"
    >
      <span>⌂</span>
      Все в разделе
      <strong>{{ filesStore.scopedFiles.length }}</strong>
    </button>

    <div class="tree-section-title">Папки</div>

    <button
      v-for="folder in scopeFolders"
      :key="folder.id"
      class="tree-item"
      :class="{ 'tree-item--active': filesStore.activeFolderId === folder.id }"
      @click="filesStore.setActiveFolder(folder.id)"
    >
      <span class="folder-icon">▰</span>
      <span>{{ folder.name }}</span>
      <strong>{{ countFiles(folder.id) }}</strong>
    </button>

    <div class="tree-access-note">
      <strong>Права доступа</strong>
      <span>Личные файлы можно оставить приватными или поделиться с конкретными коллегами.</span>
    </div>
  </aside>
</template>
