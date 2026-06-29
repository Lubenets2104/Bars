<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useAuthStore } from '@/shared/stores/auth.store'
import { useFilesStore } from '@/shared/stores/files.store'
import { useChatStore } from '@/shared/stores/chat.store'

const authStore = useAuthStore()
const filesStore = useFilesStore()
const chatStore = useChatStore()
const selectedUserId = ref('user-intern')
const selectedUser = computed(() => authStore.users.find((user) => user.id === selectedUserId.value))

onMounted(async () => {
  await authStore.loadUsers()
  if (authStore.users.length && !authStore.users.some((user) => user.id === selectedUserId.value)) {
    selectedUserId.value = authStore.users[0].id
  }
})

async function login() {
  await authStore.loginAs(selectedUserId.value)
  await Promise.all([filesStore.loadInitialData(), chatStore.loadInitialData()])
}
</script>

<template>
  <div class="auth-overlay">
    <section class="auth-card auth-card--wide">
      <div class="auth-card__badge">OnboardAI</div>
      <h2>Вход в корпоративный ассистент</h2>
      <p>
        Для MVP доступны демо-аккаунты сотрудников из разных отделов. Так можно проверить личные файлы,
        общую базу знаний, шэринг и права доступа без полноценной авторизации.
      </p>

      <div class="auth-status" :class="{ 'auth-status--offline': !authStore.backendAvailable }">
        {{ authStore.backendAvailable ? 'Backend подключён' : 'Работаем в демо-режиме, backend недоступен' }}
      </div>

      <div class="account-grid">
        <button
          v-for="user in authStore.users"
          :key="user.id"
          class="account-card"
          :class="{ 'account-card--active': selectedUserId === user.id }"
          @click="selectedUserId = user.id"
        >
          <strong>{{ user.name }}</strong>
          <span>{{ user.roleLabel || user.role }}</span>
          <small>{{ user.department }} · {{ user.position }}</small>
        </button>
      </div>

      <div v-if="selectedUser" class="auth-selected-user">
        <span>Выбран аккаунт</span>
        <strong>{{ selectedUser.name }}</strong>
        <small>{{ selectedUser.email }}</small>
      </div>

      <button class="primary-button primary-button--wide" :disabled="authStore.isLoadingUsers" @click="login">
        {{ authStore.isLoadingUsers ? 'Загружаем аккаунты...' : 'Войти' }}
      </button>
    </section>
  </div>
</template>
