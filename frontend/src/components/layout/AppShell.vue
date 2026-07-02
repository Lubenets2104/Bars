<script setup lang="ts">
import Sidebar from '@/components/layout/Sidebar.vue'
import TopBar from '@/components/layout/TopBar.vue'

const activePanel = defineModel<'chat' | 'files' | 'messages'>('activePanel', { required: true })
</script>

<template>
  <div class="app-shell">
    <Sidebar v-model:active-panel="activePanel" />
    <main class="app-main">
      <TopBar />
      <section class="workspace-card">
        <slot name="main" />
      </section>
    </main>
  </div>
</template>
