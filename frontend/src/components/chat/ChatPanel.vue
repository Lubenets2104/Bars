<script setup lang="ts">
import { nextTick, ref } from 'vue'
import MessageBubble from '@/components/chat/MessageBubble.vue'
import { useChatStore } from '@/shared/stores/chat.store'

const chatStore = useChatStore()
const messageText = ref('')
const isRecording = ref(false)

async function send() {
  await chatStore.sendMessage(messageText.value)
  messageText.value = ''
  await nextTick()
}

function toggleVoiceStub() {
  isRecording.value = !isRecording.value
}
</script>

<template>
  <div class="chat-layout">
    <section class="chat-main">
      <div class="section-heading">
        <div>
          <p class="eyebrow">Текстовый канал</p>
          <h2>AI-чат</h2>
        </div>
        <span class="soft-badge">RAG mock</span>
      </div>

      <div class="messages-panel">
        <MessageBubble
          v-for="message in chatStore.messages"
          :key="message.id"
          :message="message"
        />
        <div v-if="chatStore.isAnswering" class="typing-row">
          <span /> <span /> <span />
        </div>
      </div>

      <form class="chat-input" @submit.prevent="send">
        <input
          v-model="messageText"
          placeholder="Спросите про отпуск, доступы, Wi‑Fi или онбординг..."
        />
        <button
          type="button"
          class="voice-button"
          :class="{ 'voice-button--active': isRecording }"
          @click="toggleVoiceStub"
          title="Заглушка Push-to-Talk"
        >
          🎙
        </button>
        <button class="primary-button" type="submit">Отправить</button>
      </form>
    </section>

    <aside class="chat-side-card">
      <h3>Заглушки интеграций</h3>
      <ul class="clean-list">
        <li><span>REST</span> `/api/chat`</li>
        <li><span>WebSocket</span> `/ws/voice`</li>
        <li><span>Voice</span> Push-to-Talk</li>
        <li><span>Sources</span> ссылки на документы</li>
      </ul>
    </aside>
  </div>
</template>
