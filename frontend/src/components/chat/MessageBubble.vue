<script setup lang="ts">
import { computed } from 'vue'
import DOMPurify from 'dompurify'
import { Remarkable } from 'remarkable'
import type { ChatMessage, DirectMessage } from '@/shared/types'
import { formatDate } from '@/shared/utils/format'
import { useAuthStore } from '@/shared/stores/auth.store'
import { currentAudioUrl, playSingletonAudio, stopAudio } from '@/shared/utils/audioPlayer'

const authStore = useAuthStore()

const props = defineProps<{
  message: ChatMessage | DirectMessage
}>()

const markdown = new Remarkable({
  breaks: true,
  linkify: true,
  typographer: false,
  html: false,
})

const isDirectMessage = (msg: ChatMessage | DirectMessage): msg is DirectMessage => {
  return 'employeeId' in msg
}

const isMine = (msg: ChatMessage | DirectMessage): boolean => {
  if (isDirectMessage(msg)) {
    return msg.senderId === authStore.userId
  }
  return msg.role === 'user'
}

const renderedMessage = computed(() => {
  if (isDirectMessage(props.message)) return ''
  return DOMPurify.sanitize(markdown.render(props.message.text))
})

const isCurrentAudio = computed(() => {
  return !isDirectMessage(props.message) && props.message.audioUrl === currentAudioUrl.value
})

function toggleAudio(url?: string | null) {
  if (!url) return
  if (currentAudioUrl.value === url) {
    stopAudio()
    return
  }
  playSingletonAudio(url)
}
</script>

<template>
  <article
    class="message"
    :class="[`message--${isMine(message) ? 'user' : 'assistant'}`]"
  >
    <div class="message__body">
      <span v-if="!isDirectMessage(message) && !isMine(message)" class="message__author">Барс</span>
      <div v-if="!isDirectMessage(message)" class="message__content" v-html="renderedMessage" />
      <p v-else>{{ message.text }}</p>
      <div v-if="!isDirectMessage(message) && message.sources?.length" class="message__sources">
        <span v-for="source in message.sources" :key="source.id">{{ source.name }}</span>
      </div>
      <button
        v-if="!isDirectMessage(message) && !isMine(message) && message.audioUrl"
        class="message__audio"
        type="button"
        :title="isCurrentAudio ? 'Stop audio' : 'Play audio'"
        @click="toggleAudio(message.audioUrl)"
      >
        {{ isCurrentAudio ? '■' : '▶' }}
      </button>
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

.message__content :deep(p) {
  margin: 0;
}

.message__content :deep(p + p) {
  margin-top: 8px;
}

.message__audio {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  margin-top: 10px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--fill-soft);
  color: var(--amber);
  cursor: pointer;
}

.message__audio:hover {
  border-color: var(--amber);
}
</style>
