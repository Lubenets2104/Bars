<script setup lang="ts">
const activePanel = defineModel<'chat' | 'files' | 'messages'>('activePanel', { required: true })

const navItems = [
  { id: 'chat', label: 'AI-чат', icon: '✦' },
  { id: 'files', label: 'База знаний', icon: '▣' },
  { id: 'messages', label: 'Сообщения', icon: '✉' },
] as const
</script>

<template>
  <aside class="sidebar">
    <div class="brand">
      <div class="brand__logo">AI</div>
      <div>
        <strong>OnboardAI</strong>
        <span>Corporate assistant</span>
      </div>
    </div>

    <nav class="sidebar__nav">
      <button
        v-for="item in navItems"
        :key="item.id"
        class="nav-button"
        :class="{ 'nav-button--active': activePanel === item.id }"
        @click="activePanel = item.id"
      >
        <span>{{ item.icon }}</span>
        {{ item.label }}
      </button>
    </nav>

  </aside>
</template>

<style scoped>
.sidebar {
  display: flex;
  flex-direction: column;
  min-height: calc(100vh - 44px);
  padding: 22px;
  border: 1px solid rgba(255, 255, 255, 0.72);
  border-radius: var(--radius-lg);
  background: rgba(255, 255, 255, 0.62);
  backdrop-filter: blur(18px);
  box-shadow: var(--shadow);
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 30px;
}

.brand__logo {
  display: grid;
  place-items: center;
  width: 48px;
  height: 48px;
  border-radius: 16px;
  color: white;
  font-weight: 800;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
}

.brand span,
.sidebar__hint {
  color: var(--muted);
}

.brand span {
  display: block;
  font-size: 12px;
}

.sidebar__nav {
  display: grid;
  gap: 10px;
}

.nav-button {
  width: 100%;
  border: 0;
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--text);
  border-radius: 16px;
  background: transparent;
  padding: 13px 14px;
  text-align: left;
}

.nav-button:hover,
.nav-button--active {
  background: rgba(81, 119, 255, 0.1);
}

.nav-button--active {
  color: #294bd6;
  font-weight: 700;
}

.sidebar__hint {
  margin-top: auto;
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 14px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.7);
  font-size: 13px;
  line-height: 1.45;
}

.hint-dot {
  width: 9px;
  height: 9px;
  margin-top: 5px;
  flex: 0 0 auto;
  border-radius: 99px;
  background: var(--accent-2);
}

@media (max-width: 1024px) {
  .sidebar {
    display: none;
  }
}
</style>
