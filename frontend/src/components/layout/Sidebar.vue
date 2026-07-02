<script setup lang="ts">
const activePanel = defineModel<'chat' | 'files' | 'messages'>('activePanel', { required: true })

const navItems = [
  { id: 'chat', label: 'AI-чат', icon: '✦' },
  { id: 'files', label: 'База знаний', icon: '▣' },
  { id: 'messages', label: 'Сообщения', icon: '💬' },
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

    <div class="sidebar__hint">
      <span class="hint-dot" />
      MVP-режим: данные пока моковые, интерфейс готовится под FastAPI.
    </div>
  </aside>
</template>
