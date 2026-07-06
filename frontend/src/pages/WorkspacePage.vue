<script setup lang="ts">
import { onMounted, ref } from 'vue'
import AppShell from '@/components/layout/AppShell.vue'
import ChatPanel from '@/components/chat/ChatPanel.vue'
import FileWorkspace from '@/components/files/FileWorkspace.vue'
import MessagesPanel from '@/components/chat/MessagesPanel.vue'
import { useFilesStore } from '@/shared/stores/files.store'
import { useChatStore } from '@/shared/stores/chat.store'

const activePanel = ref<'chat' | 'files' | 'messages'>('files')
const filesStore = useFilesStore()
const chatStore = useChatStore()

onMounted(async () => {
  await Promise.all([
    filesStore.loadInitialData(),
    chatStore.loadInitialData(),
  ])
})
</script>

<template>
  <AppShell v-model:active-panel="activePanel">
    <template #main>
      <ChatPanel v-if="activePanel === 'chat'" />
      <FileWorkspace v-else-if="activePanel === 'files'" />
      <MessagesPanel v-else-if="activePanel === 'messages'" />
    </template>
  </AppShell>
</template>
