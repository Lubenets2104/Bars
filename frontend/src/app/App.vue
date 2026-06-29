<script setup lang="ts">
import AuthOverlay from '@/components/auth/AuthOverlay.vue'
import { useAuthStore } from '@/shared/stores/auth.store'

const authStore = useAuthStore()
</script>

<template>
  <RouterView />
  <AuthOverlay v-if="!authStore.isAuthorized" />
</template>
