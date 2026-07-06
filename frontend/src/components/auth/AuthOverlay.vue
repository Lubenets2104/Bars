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
  window.location.reload()
}
</script>

<template>
  <div class="auth-overlay">
    <section class="auth-card auth-card--wide">
      <div class="auth-brand">
        <span class="auth-brand__logo" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="22" height="22" fill="none">
            <g stroke="#a9731f" stroke-width="2" stroke-linecap="round">
              <path d="M12 4a8 8 0 0 1 7.4 5" />
              <path d="M19.8 13.5a8 8 0 0 1-11.3 5.7" />
              <path d="M5 16.5a8 8 0 0 1 1.8-10.5" />
            </g>
            <circle cx="12" cy="12" r="2.2" fill="#a9731f" />
          </svg>
        </span>
        <span class="auth-brand__name">Барс</span>
        <span class="auth-brand__hint">база знаний</span>
      </div>
      <h2>Вход в базу знаний</h2>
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

<style scoped>
.auth-overlay {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: grid;
  place-items: center;
  background: rgba(18, 27, 38, 0.42);
}

.auth-card {
  width: min(440px, calc(100vw - 40px));
  padding: 30px;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 8px 24px rgba(31, 36, 39, 0.12);
}

.auth-card--wide {
  width: min(760px, calc(100vw - 40px));
}

.auth-card h2 {
  margin-bottom: 0;
  font-size: 22px;
  letter-spacing: -0.02em;
}

.auth-card p {
  margin: 0;
  font-size: 14px;
  line-height: 1.5;
  color: var(--muted);
}

.auth-brand {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 18px;
}

.auth-brand__logo {
  align-self: center;
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--line);
  background: var(--fill-soft);
}

.auth-brand__name {
  font-size: 19px;
  font-weight: 600;
}

.auth-brand__hint {
  color: var(--muted);
  font-family: var(--mono);
  font-size: 10px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.auth-status {
  display: inline-flex;
  align-items: center;
  width: fit-content;
  margin: 8px 0 18px;
  padding: 7px 11px;
  border-radius: 999px;
  background: rgba(54, 179, 126, 0.12);
  color: #176a45;
  font-size: 13px;
  font-weight: 600;
}

.auth-status--offline {
  background: rgba(255, 171, 0, 0.16);
  color: #946200;
}

.account-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin: 10px 0 16px;
}

.account-card {
  appearance: none;
  border: 1px solid #dce3ef;
  border-radius: 8px;
  background: #fff;
  padding: 14px;
  text-align: left;
  cursor: pointer;
  display: grid;
  gap: 4px;
  transition: border-color .18s ease, box-shadow .18s ease, transform .18s ease;
}

.account-card:hover {
  transform: translateY(-1px);
  border-color: #b9c7da;
  box-shadow: 0 8px 24px rgba(31, 36, 39, 0.12);
}

.account-card--active {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(46, 89, 74, .14);
}

.account-card strong {
  color: #172033;
}

.account-card span {
  font-size: 13px;
  font-weight: 600;
  color: #3f4d64;
}

.account-card small {
  color: #7a8497;
  line-height: 1.35;
}

.auth-selected-user {
  display: grid;
  gap: 2px;
  margin: 8px 0 16px;
  padding: 12px 14px;
  border-radius: 8px;
  background: var(--fill-soft);
  border: 1px solid #e2e7f0;
}

.auth-selected-user span,
.auth-selected-user small {
  color: #778196;
  font-size: 13px;
}

@media (max-width: 680px) {
  .account-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .auth-card {
    padding: 20px;
    border-radius: 10px;
  }

  .auth-card h2 {
    font-size: 18px;
  }

  .auth-card p {
    font-size: 13px;
  }

  .auth-brand {
    margin-bottom: 14px;
  }

  .auth-status {
    margin: 6px 0 14px;
    padding: 6px 10px;
    font-size: 12px;
  }

  .account-card {
    padding: 12px;
  }

  .account-card strong {
    font-size: 14px;
  }

  .account-card span {
    font-size: 12px;
  }

  .account-card small {
    font-size: 11px;
  }

  .auth-selected-user {
    padding: 10px 12px;
  }

  .auth-selected-user span,
  .auth-selected-user small {
    font-size: 12px;
  }
}

@media (max-width: 380px) {
  .auth-card {
    padding: 16px;
    border-radius: 8px;
  }

  .auth-card h2 {
    font-size: 16px;
  }

  .auth-card p {
    font-size: 12px;
  }

  .account-card {
    padding: 10px;
  }

  .account-card strong {
    font-size: 13px;
  }

  .account-card span {
    font-size: 11px;
  }

  .account-card small {
    font-size: 10px;
  }
}
</style>
