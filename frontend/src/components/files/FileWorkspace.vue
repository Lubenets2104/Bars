<script setup lang="ts">
import { computed } from 'vue'
import FileTree from '@/components/files/FileTree.vue'
import FileUploadZone from '@/components/files/FileUploadZone.vue'
import FileList from '@/components/files/FileList.vue'
import FileDetailsDrawer from '@/components/files/FileDetailsDrawer.vue'
import { useFilesStore } from '@/shared/stores/files.store'
import { scopeLabel } from '@/shared/utils/format'

const filesStore = useFilesStore()
const activeFolderName = computed(() => filesStore.activeFolder?.name ?? 'Все документы')
const headingTitle = computed(() => `${scopeLabel(filesStore.activeScope)} · ${activeFolderName.value}`)
</script>

<template>
  <div class="files-layout">
    <FileTree />

    <section class="files-content">
      <div class="section-heading section-heading--files">
        <div>
          <p class="eyebrow">Документы и регламенты</p>
          <h2>{{ headingTitle }}</h2>
        </div>
        <div class="files-toolbar">
          <div class="view-toggle" aria-label="Режим отображения">
            <button
              :class="{ 'view-toggle__button--active': filesStore.viewMode === 'list' }"
              @click="filesStore.setViewMode('list')"
            >
              Список
            </button>
            <button
              :class="{ 'view-toggle__button--active': filesStore.viewMode === 'grid' }"
              @click="filesStore.setViewMode('grid')"
            >
              Сетка
            </button>
          </div>
          <div class="search-box">
            <span>⌕</span>
            <input v-model="filesStore.searchQuery" placeholder="Поиск по файлам" />
          </div>
        </div>
      </div>

      <FileUploadZone />
      <FileList />
    </section>

    <FileDetailsDrawer />
  </div>
</template>
