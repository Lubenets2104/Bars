<script setup lang="ts">
import type { EmployeeConversation } from '@/shared/types'

const props = defineProps<{
  conversations: EmployeeConversation[]
  activeId: string | null
  isLoading: boolean
}>()

const emit = defineEmits<{
  select: [conversationId: string]
}>()

function formatTime(timestamp: string): string {
  const date = new Date(timestamp)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const days = Math.floor(diff / (1000 * 60 * 60 * 24))
  
  if (days === 0) {
    return date.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
  } else if (days === 1) {
    return 'Вчера'
  } else if (days < 7) {
    return date.toLocaleDateString('ru-RU', { weekday: 'short' })
  } else {
    return date.toLocaleDateString('ru-RU', { day: 'numeric', month: 'numeric' })
  }
}

function getOtherParticipant(conversation: EmployeeConversation, currentUserId?: string) {
  return conversation.participants.find(p => p.id !== currentUserId)
}
</script>

<template>
  <div class="conversation-list">
    <div v-if="isLoading" class="loading-state">
      <p>Загрузка...</p>
    </div>
    <div v-else-if="conversations.length === 0" class="empty-state">
      <p>Нет активных диалогов</p>
    </div>
    <div v-else class="conversations">
      <button
        v-for="conversation in conversations"
        :key="conversation.id"
        class="conversation-item"
        :class="{ 'conversation-item--active': activeId === conversation.id }"
        @click="emit('select', conversation.id)"
      >
        <div class="conversation-avatar">
          {{ getOtherParticipant(conversation)?.name?.charAt(0).toUpperCase() || '?' }}
        </div>
        <div class="conversation-info">
          <div class="conversation-header">
            <span class="conversation-name">
              {{ getOtherParticipant(conversation)?.name || 'Неизвестный' }}
            </span>
            <span class="conversation-time">
              {{ formatTime(conversation.lastMessageAt) }}
            </span>
          </div>
          <p v-if="conversation.lastMessage" class="conversation-preview">
            {{ conversation.lastMessage.senderId === conversation.participants[0].id ? 'Вы: ' : '' }}
            {{ conversation.lastMessage.fileName ? '📎 Файл' : conversation.lastMessage.text }}
          </p>
        </div>
      </button>
    </div>
  </div>
</template>

<style scoped>
.conversation-list {
  flex: 1;
  overflow-y: auto;
}

.loading-state,
.empty-state {
  padding: 40px 20px;
  text-align: center;
  color: #6b7280;
  font-size: 14px;
}

.conversations {
  display: flex;
  flex-direction: column;
}

.conversation-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 20px;
  border: none;
  background: transparent;
  cursor: pointer;
  transition: background 0.2s;
  text-align: left;
  width: 100%;
}

.conversation-item:hover {
  background: #f6f7fb;
}

.conversation-item--active {
  background: #eef2ff;
}

.conversation-avatar {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: linear-gradient(135deg, #4f46e5, #7c3aed);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  font-weight: 600;
  flex-shrink: 0;
}

.conversation-info {
  flex: 1;
  min-width: 0;
}

.conversation-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.conversation-name {
  font-weight: 600;
  font-size: 14px;
  color: #172033;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.conversation-time {
  font-size: 12px;
  color: #6b7280;
  flex-shrink: 0;
  margin-left: 8px;
}

.conversation-preview {
  margin: 0;
  font-size: 13px;
  color: #6b7280;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>