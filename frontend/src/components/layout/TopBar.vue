<script setup lang="ts">
import { computed } from 'vue'
import { useAuthStore } from '@/shared/stores/auth.store'
import { useFilesStore } from '@/shared/stores/files.store'

const authStore = useAuthStore()
const filesStore = useFilesStore()
const stats = computed(() => filesStore.stats)
</script>

<template>
  <header class="topbar">
    <div>
      <p class="eyebrow">Летняя практика · фронтенд MVP</p>
      <h1>Корпоративный AI-ассистент</h1>
    </div>


    <div class="topbar__right">
      <div class="mini-stat">
        <span>{{ stats.ready }}/{{ stats.total }}</span>
        <small>готово к поиску</small>
      </div>
      <div class="mini-stat mini-stat--soft">
        <span>{{ stats.personal }}</span>
        <small>личных файлов</small>
      </div>
      <div class="profile-pill">
        <div class="avatar">{{ authStore.user?.name.slice(0, 1) ?? 'С' }}</div>
        <div>
          <strong>{{ authStore.user?.name ?? 'Стажёр' }}</strong>
          <small>{{ authStore.user?.role ?? 'Frontend Intern' }}</small>
        </div>
      </div>
    </div>
  </header>
</template>
