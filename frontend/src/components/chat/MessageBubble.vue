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
      <span v-if="!isDirectMessage(message) && !isMine(message)" class="message__author">Барс</span>
      <p>{{ message.text }}</p>
      <div v-if="!isDirectMessage(message) && message.sources?.length" class="message__sources">
        <span v-for="source in message.sources" :key="source.id">{{ source.name }}</span>
      </div>
    </div>
    <time>{{ formatDate(message.createdAt) }}</time>
  </article>
</template>

<style scoped>
.message__author {
  display: block;
  margin-bottom: 4px;
  color: var(--amber);
  font-family: var(--mono);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

.message__sources {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px dashed var(--line);
}

.message__sources span {
  display: inline-flex;
  align-items: center;
  padding: 3px 7px;
  border: 1px solid var(--line);
  border-radius: 4px;
  background: var(--fill-soft);
  color: var(--muted);
  font-family: var(--mono);
  font-size: 10.5px;
}
</style>
