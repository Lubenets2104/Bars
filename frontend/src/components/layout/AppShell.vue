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
    <nav class="mobile-nav">
      <button
        v-for="item in navItems"
        :key="item.id"
        class="mobile-nav__item"
        :class="{ 'mobile-nav__item--active': activePanel === item.id }"
        @click="activePanel = item.id"
      >
        <span class="mobile-nav__icon">{{ item.icon }}</span>
        <span class="mobile-nav__label">{{ item.label }}</span>
      </button>
    </nav>
  </div>
</template>

<script lang="ts">
const navItems = [
  { id: 'chat' as const, label: 'AI-чат', icon: '✦' },
  { id: 'files' as const, label: 'База знаний', icon: '▣' },
  { id: 'messages' as const, label: 'Сообщения', icon: '✉' },
]
</script>

<style scoped>
.app-shell {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  min-height: 100vh;
  padding: 22px;
  gap: 22px;
}

.app-main {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  gap: 18px;
}

.workspace-card {
  min-height: 0;
  overflow: hidden;
  border-radius: var(--radius-lg);
}

.mobile-nav {
  display: none;
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 100;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(12px);
  border-top: 1px solid var(--line);
  padding: 8px 12px;
  padding-bottom: env(safe-area-inset-bottom, 8px);
}

.mobile-nav__item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 8px 4px;
  border: 0;
  background: transparent;
  color: var(--muted);
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
  border-radius: 12px;
  transition: all 0.2s;
}

.mobile-nav__item--active {
  color: #294bd6;
  background: var(--accent-soft);
}

.mobile-nav__icon {
  font-size: 20px;
  line-height: 1;
}

@media (max-width: 1024px) {
  .app-shell {
    grid-template-columns: 1fr;
    padding: 14px;
    gap: 14px;
    padding-bottom: 80px;
  }

  .sidebar {
    display: none;
  }

  .mobile-nav {
    display: flex;
  }

  .workspace-card {
    border-radius: 16px;
    min-height: calc(100vh - 160px);
  }
}

@media (max-width: 640px) {
  .app-shell {
    padding: 8px;
    gap: 10px;
    padding-bottom: 76px;
  }

  .workspace-card {
    border-radius: 16px;
    min-height: calc(100vh - 140px);
  }

  .mobile-nav {
    padding: 6px 8px;
  }

  .mobile-nav__item {
    padding: 6px 4px;
    font-size: 10px;
  }

  .mobile-nav__icon {
    font-size: 18px;
  }
}
</style>
