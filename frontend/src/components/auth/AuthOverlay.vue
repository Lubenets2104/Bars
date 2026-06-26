<script setup lang="ts">
import { ref } from 'vue'
import { useAuthStore } from '@/shared/stores/auth.store'

const authStore = useAuthStore()
const name = ref('Стажёр')
</script>

<template>
  <div class="auth-overlay">
    <section class="auth-card">
      <div class="auth-card__badge">OnboardAI</div>
      <h2>Вход в корпоративный ассистент</h2>
      <p>
        Это заглушка авторизации для MVP. Позже сюда можно подключить JWT, OAuth,
        корпоративный SSO или простую авторизацию через backend.
      </p>

      <label class="field-label" for="name">Имя пользователя</label>
      <input id="name" v-model="name" class="text-field" placeholder="Например, Семён" />

      <button class="primary-button primary-button--wide" @click="authStore.login(name)">
        Войти в демо-режим
      </button>
    </section>
  </div>
</template>
