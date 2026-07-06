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
        <svg v-if="item.id === 'chat'" class="mobile-nav__icon" viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M3.5 4.5h13v9h-9l-4 3.5z" />
        </svg>
        <svg v-else-if="item.id === 'files'" class="mobile-nav__icon" viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M2.5 5.5a1.5 1.5 0 0 1 1.5-1.5h3.5l1.8 2h6.7a1.5 1.5 0 0 1 1.5 1.5v7a1.5 1.5 0 0 1-1.5 1.5H4a1.5 1.5 0 0 1-1.5-1.5z" />
        </svg>
        <svg v-else class="mobile-nav__icon" viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M17 3.5 3 8.5l5.5 3 3 5.5z" />
          <path d="M17 3.5 8.5 11.5" />
        </svg>
        <span class="mobile-nav__label">{{ item.label }}</span>
      </button>
    </nav>
  </div>
</template>

<script lang="ts">
const navItems = [
  { id: 'chat' as const, label: 'Ассистент' },
  { id: 'files' as const, label: 'Документы' },
  { id: 'messages' as const, label: 'Сообщения' },
]
</script>

<style scoped>
.app-shell {
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
  min-height: 100vh;
}

.app-main {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
}

.workspace-card {
  min-height: 0;
  overflow: hidden;
  background: var(--bg);
}

.mobile-nav {
  display: none;
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 100;
  background: var(--ink-2);
  border-top: 1px solid #171d20;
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
  color: #aeb7b1;
  font-size: 11px;
  font-weight: 500;
  cursor: pointer;
  border-radius: var(--radius-sm);
}

.mobile-nav__item--active {
  color: #f2f4f1;
}

.mobile-nav__item--active .mobile-nav__icon {
  color: #d9a441;
}

@media (max-width: 1024px) {
  .app-shell {
    grid-template-columns: 1fr;
    padding-bottom: 64px;
  }

  .sidebar {
    display: none;
  }

  .mobile-nav {
    display: flex;
  }

  .workspace-card {
    min-height: calc(100vh - 130px);
  }
}

@media (max-width: 640px) {
  .app-shell {
    padding-bottom: 62px;
  }

  .mobile-nav {
    padding: 6px 8px;
  }

  .mobile-nav__item {
    padding: 6px 4px;
    font-size: 10px;
  }
}
</style>
