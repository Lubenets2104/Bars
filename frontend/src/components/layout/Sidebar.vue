<script setup lang="ts">
const activePanel = defineModel<'chat' | 'files' | 'messages'>('activePanel', { required: true })

const navItems = [
  { id: 'chat', label: 'Ассистент' },
  { id: 'files', label: 'Документы' },
  { id: 'messages', label: 'Сообщения' },
] as const
</script>

<template>
  <aside class="sidebar">
    <div class="brand">
      <div class="brand__logo" aria-hidden="true">
        <!-- Розетка барса: разорванное кольцо вокруг точки -->
        <svg viewBox="0 0 24 24" width="26" height="26" fill="none">
          <g stroke="#d9a441" stroke-width="2" stroke-linecap="round">
            <path d="M12 4a8 8 0 0 1 7.4 5" />
            <path d="M19.8 13.5a8 8 0 0 1-11.3 5.7" />
            <path d="M5 16.5a8 8 0 0 1 1.8-10.5" />
          </g>
          <circle cx="12" cy="12" r="2.2" fill="#d9a441" />
        </svg>
      </div>
      <div>
        <strong>Барс</strong>
        <span>база знаний</span>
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
        <svg v-if="item.id === 'chat'" class="nav-button__icon" viewBox="0 0 20 20" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M3.5 4.5h13v9h-9l-4 3.5z" />
        </svg>
        <svg v-else-if="item.id === 'files'" class="nav-button__icon" viewBox="0 0 20 20" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M2.5 5.5a1.5 1.5 0 0 1 1.5-1.5h3.5l1.8 2h6.7a1.5 1.5 0 0 1 1.5 1.5v7a1.5 1.5 0 0 1-1.5 1.5H4a1.5 1.5 0 0 1-1.5-1.5z" />
        </svg>
        <svg v-else class="nav-button__icon" viewBox="0 0 20 20" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M17 3.5 3 8.5l5.5 3 3 5.5z" />
          <path d="M17 3.5 8.5 11.5" />
        </svg>
        {{ item.label }}
      </button>
    </nav>

    <p class="sidebar__footer">внутренний контур компании</p>
  </aside>
</template>

<style scoped>
.sidebar {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  padding: 22px 14px 18px;
  border-right: 1px solid #171d20;
  background: var(--ink-2);
  color: #c4ccc8;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0 8px 28px;
}

.brand__logo {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  border-radius: 10px;
  background: #21272b;
  border: 1px solid #343c41;
}

.brand strong {
  display: block;
  color: #f2f4f1;
  font-size: 17px;
  font-weight: 600;
  letter-spacing: 0.01em;
}

.brand span {
  display: block;
  color: #8b958f;
  font-family: var(--mono);
  font-size: 10px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.sidebar__nav {
  display: grid;
  gap: 2px;
}

.nav-button {
  position: relative;
  width: 100%;
  border: 0;
  display: flex;
  align-items: center;
  gap: 11px;
  color: #aeb7b1;
  border-radius: var(--radius-sm);
  background: transparent;
  padding: 11px 12px;
  text-align: left;
  font-size: 14px;
}

.nav-button__icon {
  flex: 0 0 auto;
  opacity: 0.75;
}

.nav-button:hover {
  color: #e8ebe7;
  background: rgba(255, 255, 255, 0.05);
}

.nav-button--active {
  color: #f2f4f1;
  background: rgba(255, 255, 255, 0.07);
  font-weight: 500;
}

.nav-button--active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 9px;
  bottom: 9px;
  width: 3px;
  border-radius: 2px;
  background: #d9a441;
}

.nav-button--active .nav-button__icon {
  opacity: 1;
}

.nav-button:focus-visible {
  outline: 2px solid #d9a441;
  outline-offset: 2px;
}

.sidebar__footer {
  margin: auto 8px 0;
  color: #6c766f;
  font-family: var(--mono);
  font-size: 10px;
  letter-spacing: 0.06em;
}

@media (max-width: 1024px) {
  .sidebar {
    display: none;
  }
}
</style>
