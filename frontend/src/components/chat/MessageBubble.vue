<script setup lang="ts">
import { computed } from 'vue'
import DOMPurify from 'dompurify'
import { Remarkable } from 'remarkable'
import type { ChatMessage } from '@/shared/types'
import { currentAudioUrl, playSingletonAudio, stopAudio } from '@/shared/utils/audioPlayer'
import { formatDate } from '@/shared/utils/format'

const props = defineProps<{
  message: ChatMessage
}>()

const markdown = new Remarkable({
  breaks: true,
  linkify: true,
  typographer: false,
  html: false,
})

const renderedMessage = computed(() =>
  DOMPurify.sanitize(markdown.render(props.message.text)),
)

const isCurrentAudio = computed(() => props.message.audioUrl === currentAudioUrl.value)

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
  <article class="message" :class="`message--${message.role}`">
    <div class="message__body">
      <div class="message__content" v-html="renderedMessage" />
      <div v-if="message.sources?.length" class="message__sources">
        <span v-for="source in message.sources" :key="source.id">{{ source.name }}</span>
      </div>
      <button
        v-if="message.role === 'assistant' && message.audioUrl"
        class="message__audio"
        type="button"
        :title="isCurrentAudio ? 'Остановить озвучку' : 'Озвучить ответ'"
        @click="toggleAudio(message.audioUrl)"
      >
        {{ isCurrentAudio ? '■' : '▶' }}
      </button>
    </div>
    <time>{{ formatDate(message.createdAt) }}</time>
  </article>
</template>
