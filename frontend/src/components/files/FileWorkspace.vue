<script setup lang="ts">
import { computed } from 'vue'
import FileTree from '@/components/files/FileTree.vue'
import FileUploadZone from '@/components/files/FileUploadZone.vue'
import FileList from '@/components/files/FileList.vue'
import FileDetailsDrawer from '@/components/files/FileDetailsDrawer.vue'
import { useFilesStore } from '@/shared/stores/files.store'

const filesStore = useFilesStore()
const activeFolderName = computed(() => filesStore.activeFolder?.name ?? 'База знаний')
</script>

<template>
  <div class="files-layout">
    <FileTree />

    <section class="files-content">
      <div class="section-heading section-heading--files">
        <div>
          <p class="eyebrow">Документы и регламенты</p>
          <h2>{{ activeFolderName }}</h2>
        </div>
        <div class="search-box">
          <span>⌕</span>
          <input v-model="filesStore.searchQuery" placeholder="Поиск по файлам" />
        </div>
      </div>

      <FileUploadZone />
      <FileList />
    </section>

    <FileDetailsDrawer />
  </div>
</template>
