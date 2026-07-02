<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { backendApi } from '@/shared/api/backendApi'
import { useAuthStore } from '@/shared/stores/auth.store'
import { useChatStore } from '@/shared/stores/chat.store'
import { useFilesStore } from '@/shared/stores/files.store'
import { formatDate } from '@/shared/utils/format'
import type { NotificationItem } from '@/shared/types'

const authStore = useAuthStore()
const filesStore = useFilesStore()
const chatStore = useChatStore()
const stats = computed(() => filesStore.stats)
const roleLabel = computed(() => authStore.user?.roleLabel || authStore.user?.position || authStore.user?.role || 'Стажёр')
const notifications = ref<NotificationItem[]>([])
const isNotificationsOpen = ref(false)
const unreadCount = computed(() => notifications.value.filter((item) => !item.isRead).length)

async function loadNotifications() {
  if (!authStore.isAuthorized) {
    notifications.value = []
    return
  }
  try {
    notifications.value = await backendApi.getNotifications(authStore.userId)
  } catch {
    notifications.value = []
  }
}

async function markRead(notification: NotificationItem) {
  if (notification.isRead) return
  try {
    const updated = await backendApi.markNotificationRead(notification.id, authStore.userId)
    notifications.value = notifications.value.map((item) => item.id === updated.id ? updated : item)
  } catch {
    notification.isRead = true
  }
}

function logout() {
  filesStore.resetSession()
  chatStore.resetSession()
  notifications.value = []
  authStore.logout()
}

onMounted(() => {
  void loadNotifications()
})

watch(() => authStore.userId, () => {
  void loadNotifications()
})

watch(() => filesStore.files.length, () => {
  void loadNotifications()
})
</script>

<template>
  <header class="topbar">
    <div>
      <p class="eyebrow">Летняя практика · fullstack RAG MVP</p>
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

      <div class="notifications-menu">
        <button class="notifications-button" @click="isNotificationsOpen = !isNotificationsOpen">
          🔔
          <span v-if="unreadCount">{{ unreadCount }}</span>
        </button>
      <Teleport to="body">
        <div v-if="isNotificationsOpen" class="notifications-dropdown">
          <header>
            <strong>Уведомления</strong>
            <small>{{ unreadCount ? `${unreadCount} новых` : 'новых нет' }}</small>
          </header>
          <button
            v-for="notice in notifications"
            :key="notice.id"
            class="notification-item"
            :class="{ 'notification-item--unread': !notice.isRead }"
            @click="markRead(notice)"
          >
            <strong>{{ notice.title }}</strong>
            <span>{{ notice.text }}</span>
            <small>{{ formatDate(notice.createdAt) }}</small>
          </button>
          <p v-if="!notifications.length" class="muted-note notifications-empty">Пока ничего нового.</p>
        </div>
      </Teleport>
      </div>

      <div class="profile-pill">
        <div class="avatar">{{ authStore.user?.name.slice(0, 1) ?? 'С' }}</div>
        <div>
          <strong>{{ authStore.user?.name ?? 'Стажёр' }}</strong>
          <small>{{ roleLabel }}</small>
        </div>
      </div>
      <button class="logout-button" @click="logout">Выйти</button>
    </div>
  </header>
</template>
