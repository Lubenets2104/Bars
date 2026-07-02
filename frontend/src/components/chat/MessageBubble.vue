<script setup lang="ts">
import type { ChatMessage, DirectMessage } from '@/shared/types'
import { formatDate } from '@/shared/utils/format'

defineProps<{
  message: ChatMessage | DirectMessage
}>()

const isDirectMessage = (msg: ChatMessage | DirectMessage): msg is DirectMessage => {
  return 'employeeId' in msg
}
</script>

<template>
  <article 
    class="message" 
    :class="[
      `message--${isDirectMessage(message) ? (message.senderId === 'me' ? 'user' : 'assistant') : message.role}`
    ]"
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
