<script setup lang="ts">
import type { ChatMessage, DirectMessage } from '@/shared/types'
import { formatDate } from '@/shared/utils/format'
import { useAuthStore } from '@/shared/stores/auth.store'

const authStore = useAuthStore()

defineProps<{
  message: ChatMessage | DirectMessage
}>()

const isDirectMessage = (msg: ChatMessage | DirectMessage): msg is DirectMessage => {
  return 'employeeId' in msg
}

const isMine = (msg: ChatMessage | DirectMessage): boolean => {
  if (isDirectMessage(msg)) {
    return msg.senderId === authStore.userId
  }
  return msg.role === 'user'
}
</script>

<template>
  <article 
    class="message" 
    :class="[`message--${isMine(message) ? 'user' : 'assistant'}`]"
  >
    <div class="message__body">
      <p>{{ message.text }}</p>
      <div v-if="!isDirectMessage(message) && message.sources?.length" class="message__sources">
        <span v-for="source in message.sources" :key="source.id">{{ source.name }}</span>
      </div>
    </div>
    <time>{{ formatDate(message.createdAt) }}</time>
  </article>
</template>
