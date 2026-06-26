<script setup lang="ts">
import type { ChatMessage } from '@/shared/types'
import { formatDate } from '@/shared/utils/format'

defineProps<{
  message: ChatMessage
}>()
</script>

<template>
  <article class="message" :class="`message--${message.role}`">
    <div class="message__body">
      <p>{{ message.text }}</p>
      <div v-if="message.sources?.length" class="message__sources">
        <span v-for="source in message.sources" :key="source.id">{{ source.name }}</span>
      </div>
    </div>
    <time>{{ formatDate(message.createdAt) }}</time>
  </article>
</template>
