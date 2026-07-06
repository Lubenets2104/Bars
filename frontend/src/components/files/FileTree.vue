<script setup lang="ts">
import { computed, ref } from 'vue'
import { useFilesStore } from '@/shared/stores/files.store'
import { useAuthStore } from '@/shared/stores/auth.store'
import type { FileScope } from '@/shared/types'

const filesStore = useFilesStore()
const authStore = useAuthStore()
const scopeFolders = computed(() => filesStore.scopeFolders)
const newFolderName = ref('')
const isCreatingFolder = ref(false)
const activeFolder = computed(() => filesStore.activeFolder)
const canCreateFolder = computed(() => filesStore.activeScope === 'personal' || (filesStore.activeScope === 'common' && authStore.user?.role === 'super_admin'))
const canDeleteActiveFolder = computed(() => Boolean(activeFolder.value && !activeFolder.value.isSeed && filesStore.activeScope !== 'shared'))

const scopes: { id: FileScope; label: string; hint: string }[] = [
  { id: 'common', label: 'Общая база', hint: 'регламенты компании' },
  { id: 'personal', label: 'Личные файлы', hint: 'только ваши документы' },
  { id: 'shared', label: 'Полученные', hint: 'документы от коллег' },
]

function countFiles(folderId: string) {
  return filesStore.files.filter((file) => file.folderId === folderId && file.scope === filesStore.activeScope).length
}

function countScope(scope: FileScope) {
  return filesStore.files.filter((file) => file.scope === scope).length
}

function createFolder() {
  filesStore.createFolder(newFolderName.value)
  newFolderName.value = ''
  isCreatingFolder.value = false
}

function deleteActiveFolder() {
  if (!activeFolder.value) return

  const approved = confirm(`Удалить папку «${activeFolder.value.name}»? Файлы будут перенесены в основной раздел.`)
  if (!approved) return

  filesStore.deleteFolder(activeFolder.value.id)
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
      <span class="folder-icon"><svg viewBox="0 0 20 20" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m3 9 7-6 7 6v8h-5v-5H8v5H3z" /></svg></span>
      Все в разделе
      <strong>{{ filesStore.scopedFiles.length }}</strong>
    </button>

    <div class="tree-section-title tree-section-title--with-action">
      <span>Папки</span>
      <button v-if="canCreateFolder" class="tree-mini-action" title="Создать папку" @click="isCreatingFolder = !isCreatingFolder"><svg viewBox="0 0 20 20" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" aria-hidden="true"><path d="M10 4v12M4 10h12" /></svg></button>
    </div>

    <form v-if="isCreatingFolder && canCreateFolder" class="folder-create-form" @submit.prevent="createFolder">
      <input v-model="newFolderName" placeholder="Название папки" autofocus />
      <button class="primary-button" :disabled="!newFolderName.trim()">Создать</button>
    </form>

    <button
      v-for="folder in scopeFolders"
      :key="folder.id"
      class="tree-item"
      :class="{ 'tree-item--active': filesStore.activeFolderId === folder.id }"
      @click="filesStore.setActiveFolder(folder.id)"
    >
      <span class="folder-icon"><svg viewBox="0 0 20 20" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.5 5.5a1.5 1.5 0 0 1 1.5-1.5h3.5l1.8 2h6.7a1.5 1.5 0 0 1 1.5 1.5v7a1.5 1.5 0 0 1-1.5 1.5H4a1.5 1.5 0 0 1-1.5-1.5z" /></svg></span>
      <span>{{ folder.name }}</span>
      <strong>{{ countFiles(folder.id) }}</strong>
    </button>

    <button
      v-if="canDeleteActiveFolder"
      class="danger-button tree-delete-folder"
      @click="deleteActiveFolder"
    >
      Удалить выбранную папку
    </button>

    <div class="tree-access-note">
      <strong>Права доступа</strong>
      <span>Личные файлы принадлежат автору. Полученные документы появляются в отдельном разделе, а общую базу пополняет главный администратор.</span>
    </div>
  </aside>
</template>
