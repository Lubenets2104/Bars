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
    // Сервер не подтвердил прочтение — оставляем уведомление непрочитанным,
    // иначе счётчик разойдётся с реальным состоянием.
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
      <p class="eyebrow">Барс</p>
      <h1>Корпоративный ассистент</h1>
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
        <button class="notifications-button" title="Уведомления" @click="isNotificationsOpen = !isNotificationsOpen">
          <svg viewBox="0 0 20 20" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M10 3a4.5 4.5 0 0 0-4.5 4.5c0 3.5-1.5 5-1.5 5h12s-1.5-1.5-1.5-5A4.5 4.5 0 0 0 10 3z" />
            <path d="M8.5 15.5a1.6 1.6 0 0 0 3 0" />
          </svg>
          <span v-if="unreadCount">{{ unreadCount }}</span>
        </button>
      <Teleport to="body">
        <div v-if="isNotificationsOpen" class="notifications-dropdown">
          <header>
            <strong>Уведомления</strong>
            <small>{{ unreadCount ? `${unreadCount} новых` : 'новых нет' }}</small>
            <button class="notifications-close" @click="isNotificationsOpen = false" title="Закрыть">✕</button>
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

<style scoped>
.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 64px;
  padding: 10px 24px;
  border-bottom: 1px solid var(--line);
  background: var(--panel);
}

.eyebrow {
  margin: 0 0 2px;
  color: var(--amber);
  font-family: var(--mono);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

h1,
h2,
h3,
p {
  margin-top: 0;
}

h1 {
  margin-bottom: 0;
  font-size: 17px;
  font-weight: 600;
  letter-spacing: -0.01em;
}

h2 {
  margin-bottom: 0;
  font-size: 17px;
  font-weight: 600;
  letter-spacing: -0.01em;
}

h3 {
  margin-bottom: 8px;
}

.topbar__right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.mini-stat,
.profile-pill {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--panel);
}

.mini-stat {
  display: block;
}

.mini-stat span {
  font-family: var(--mono);
  font-size: 13px;
  font-weight: 500;
}

.avatar {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 6px;
  color: var(--accent);
  background: var(--accent-soft);
  font-weight: 600;
}

.logout-button {
  min-height: 42px;
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 0 14px;
  color: #617085;
  background: #ffffff;
  font-weight: 600;
}

.logout-button:hover {
  color: var(--danger);
  border-color: rgba(199, 92, 92, .32);
  background: #fff5f5;
}

.notifications-menu {
  position: relative;
}

.notifications-button {
  position: relative;
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
  background: var(--panel);
  color: var(--muted);
  cursor: pointer;
}

.notifications-button:hover {
  color: var(--text);
  background: var(--fill-soft);
}

.notifications-button span {
  position: absolute;
  top: -5px;
  right: -5px;
  display: grid;
  min-width: 19px;
  height: 19px;
  place-items: center;
  border-radius: 999px;
  color: #fff;
  background: var(--amber);
  font-family: var(--mono);
  font-size: 10px;
  font-weight: 500;
}

.notifications-dropdown {
  position: fixed;
  top: 110px;
  right: 22px;
  z-index: 10000;
  width: 340px;
  max-height: 420px;
  overflow: auto;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 12px;
  background: #fff;
  box-shadow: 0 8px 24px rgba(31, 36, 39, 0.12);
}

.notifications-dropdown header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 6px 10px;
  gap: 8px;
}

.notifications-dropdown header small {
  color: var(--muted);
}

.notifications-close {
  display: none;
  width: 28px;
  height: 28px;
  border: 0;
  border-radius: 6px;
  background: var(--fill);
  color: var(--muted);
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.notifications-close:hover {
  background: #e2e6e1;
  color: var(--text);
}

.notification-item {
  display: grid;
  width: 100%;
  gap: 5px;
  margin-top: 8px;
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 11px 12px;
  text-align: left;
  background: var(--fill-soft);
}

.notification-item--unread {
  border-color: rgba(46, 89, 74, .32);
  background: var(--accent-soft);
}

.notification-item span,
.notification-item small {
  color: var(--muted);
  font-size: 12px;
  line-height: 1.35;
}

.notifications-empty {
  padding: 8px 6px 2px;
}

.muted-note {
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
}

@media (max-width: 1024px) {
  .topbar {
    min-height: auto;
    padding: 14px 16px;
    flex-wrap: wrap;
    gap: 10px;
  }

  .topbar__right {
    flex-wrap: wrap;
    gap: 8px;
  }

  .mini-stat {
    display: none;
  }

  .h1 {
    font-size: 20px;
  }

  .notifications-close {
    display: grid;
  }
}

@media (max-width: 640px) {
  .topbar {
    padding: 10px 12px;
    border-radius: 8px;
  }

  h1 {
    font-size: 18px;
  }

  .eyebrow {
    font-size: 11px;
  }

  .topbar__right {
    gap: 6px;
  }

  .mini-stat {
    padding: 6px 10px;
    font-size: 12px;
  }

  .profile-pill {
    padding: 6px 10px;
  }

  .avatar {
    width: 32px;
    height: 32px;
    font-size: 14px;
  }

  .profile-pill strong,
  .profile-pill small {
    font-size: 12px;
  }

  .logout-button {
    min-height: 36px;
    padding: 0 10px;
    font-size: 12px;
  }

  .notifications-button {
    width: 38px;
    height: 38px;
  }

  .notifications-dropdown {
    right: 8px;
    left: 8px;
    width: auto;
    top: 80px;
  }

  .notifications-close {
    display: grid;
  }
}

@media (max-width: 380px) {
  .topbar {
    padding: 8px 10px;
  }

  h1 {
    font-size: 16px;
  }

  .profile-pill {
    display: none;
  }

  .logout-button {
    min-height: 32px;
    padding: 0 8px;
    font-size: 11px;
  }
}
</style>
