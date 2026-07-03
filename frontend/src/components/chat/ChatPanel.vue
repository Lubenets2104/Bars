<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref } from 'vue'
import MessageBubble from '@/components/chat/MessageBubble.vue'
import { useChatStore } from '@/shared/stores/chat.store'

const chatStore = useChatStore()
const messageText = ref('')
const isRecording = ref(false)
const voiceError = ref('')
const voiceHint = ref('')
let recognition: any = null

function playVoiceCue() {
  try {
    const AudioContextConstructor = window.AudioContext || (window as any).webkitAudioContext
    if (!AudioContextConstructor) return
    const audioContext = new AudioContextConstructor()
    const oscillator = audioContext.createOscillator()
    const gain = audioContext.createGain()
    oscillator.type = 'sine'
    oscillator.frequency.value = 880
    gain.gain.setValueAtTime(0.0001, audioContext.currentTime)
    gain.gain.exponentialRampToValueAtTime(0.12, audioContext.currentTime + 0.015)
    gain.gain.exponentialRampToValueAtTime(0.0001, audioContext.currentTime + 0.16)
    oscillator.connect(gain)
    gain.connect(audioContext.destination)
    oscillator.start()
    oscillator.stop(audioContext.currentTime + 0.18)
    window.setTimeout(() => void audioContext.close(), 260)
  } catch {
    // Звук — только подсказка; если браузер заблокировал AudioContext, голосовой ввод всё равно работает.
  }
}

const voiceButtonTitle = computed(() => {
  if (isRecording.value) return 'Остановить голосовой ввод'
  return 'Голосовой ввод'
})

function getRecognitionConstructor() {
  return (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
}

async function ensureMicrophonePermission() {
  if (!navigator.mediaDevices?.getUserMedia) return
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
  stream.getTracks().forEach((track) => track.stop())
}

async function startVoiceInput() {
  voiceError.value = ''
  const Recognition = getRecognitionConstructor()

  if (!Recognition) {
    voiceError.value = 'В этом браузере нет встроенного распознавания речи. Попробуйте Chrome или Edge.'
    return
  }

  try {
    await ensureMicrophonePermission()
  } catch {
    voiceError.value = 'Браузер не получил доступ к микрофону.'
    return
  }

  recognition = new Recognition()
  recognition.lang = 'ru-RU'
  recognition.interimResults = true
  recognition.continuous = true
  recognition.maxAlternatives = 1

  const initialText = messageText.value.trim()
  let finalTranscript = ''

  recognition.onstart = () => {
    isRecording.value = true
    voiceHint.value = 'Слушаю. Говорите после сигнала — распознанные слова сразу появятся в поле.'
    playVoiceCue()
  }

  recognition.onresult = (event: any) => {
    let interimTranscript = ''

    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      const transcript = event.results[index][0]?.transcript ?? ''
      if (event.results[index].isFinal) {
        finalTranscript += transcript
      } else {
        interimTranscript += transcript
      }
    }

    const parts = [initialText, finalTranscript, interimTranscript].filter(Boolean)
    messageText.value = parts.join(' ').replace(/\s+/g, ' ').trimStart()
    if (interimTranscript || finalTranscript) voiceHint.value = 'Распознаю речь и добавляю текст в сообщение...'
  }

  recognition.onerror = (event: any) => {
    if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
      voiceError.value = 'Доступ к микрофону запрещён в браузере.'
    } else if (event.error === 'no-speech') {
      voiceError.value = 'Речь не распознана, попробуйте ещё раз.'
    } else {
      voiceError.value = 'Не удалось распознать голос. Можно продолжить ввод текстом.'
    }
  }

  recognition.onend = () => {
    isRecording.value = false
    recognition = null
    voiceHint.value = ''
  }

  recognition.start()
}

function stopVoiceInput() {
  if (recognition) recognition.stop()
  isRecording.value = false
}

function toggleVoiceInput() {
  if (isRecording.value) {
    stopVoiceInput()
    return
  }
  void startVoiceInput()
}

async function send() {
  const text = messageText.value
  if (!text.trim()) return

  messageText.value = ''
  voiceError.value = ''
  voiceHint.value = ''
  stopVoiceInput()
  await nextTick()
  await chatStore.sendMessage(text)
}

async function clearHistory() {
  await chatStore.clearHistory()
}

onBeforeUnmount(() => {
  if (recognition) recognition.abort()
})
</script>

<template>
  <div class="chat-layout">
    <section class="chat-main">
      <div class="section-heading">
        <div>
          <p class="eyebrow">История сохраняется для выбранного сотрудника</p>
          <h2>AI-чат</h2>
        </div>
        <span class="soft-badge">RAG + LLM</span>
      </div>

      <div class="messages-panel">
        <div v-if="chatStore.isHistoryLoading" class="history-loader">Загружаем историю диалога...</div>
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
          @click="toggleVoiceInput"
          :title="voiceButtonTitle"
        >
          🎙
        </button>
        <button class="primary-button" type="submit" :disabled="chatStore.isAnswering">Отправить</button>
      </form>
      <p v-if="voiceError" class="voice-note voice-note--error">{{ voiceError }}</p>
      <p v-else-if="isRecording" class="voice-note">{{ voiceHint || 'Говорите, я добавлю распознанный текст в поле сообщения.' }}</p>
    </section>

    <aside class="chat-side-card">
      <h3>Возможности чата</h3>
      <ul class="clean-list">
        <li><span>История</span> отдельно для каждого сотрудника</li>
        <li><span>RAG</span> поиск по доступным документам</li>
        <li><span>Sources</span> ссылки на документы</li>
        <li><span>Voice</span> голосовой ввод через браузер</li>
        <li><span>Privacy</span> учитываются права доступа</li>
      </ul>
      <button class="secondary-button chat-clear-button" type="button" @click="clearHistory">Очистить мою историю</button>
    </aside>
  </div>
</template>

<style scoped>
.chat-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 310px;
  gap: 18px;
  height: 100%;
  padding: 20px;
}

.chat-main {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  min-height: 0;
  padding: 20px;
}

.messages-panel {
  min-height: 0;
  overflow: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding-right: 8px;
}

.chat-input {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 48px auto;
  gap: 10px;
  margin-top: 16px;
}

.chat-input input {
  min-height: 48px;
  padding: 0 16px;
}

.voice-button {
  border: 0;
  border-radius: 16px;
  background: #eef3f8;
}

.voice-button--active {
  color: white;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
}

.typing-row {
  display: flex;
  gap: 6px;
  width: fit-content;
  padding: 14px 16px;
  border-radius: 18px;
  background: #eef3f8;
}

.typing-row span {
  width: 7px;
  height: 7px;
  border-radius: 99px;
  background: #97a3b4;
}

.chat-side-card {
  padding: 20px;
}

.clean-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 12px;
}

.clean-list li {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.clean-list span {
  color: var(--text);
  font-weight: 800;
}

.chat-clear-button {
  width: 100%;
  margin-top: 20px;
}

.voice-note {
  margin: 10px 0 0;
  color: var(--muted);
  font-size: 12px;
}

.voice-note--error {
  color: var(--danger);
  font-weight: 700;
}

.history-loader {
  width: fit-content;
  padding: 10px 14px;
  border-radius: 14px;
  color: var(--muted);
  background: #eef3f8;
  font-size: 13px;
}

@media (max-width: 1024px) {
  .chat-layout {
    grid-template-columns: 1fr;
    padding: 14px;
    gap: 14px;
  }

  .chat-side-card {
    display: none;
  }
}

@media (max-width: 640px) {
  .chat-layout {
    padding: 10px;
    gap: 10px;
  }

  .chat-main {
    padding: 14px;
  }

  .section-heading {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .section-heading h2 {
    font-size: 18px;
  }

  .messages-panel {
    padding: 12px;
    gap: 8px;
  }

  .chat-input {
    padding: 10px 12px;
    grid-template-columns: minmax(0, 1fr) 40px auto;
    gap: 8px;
    border-radius: 16px;
  }

  .chat-input input {
    min-height: 42px;
    padding: 0 12px;
    border-radius: 12px;
    font-size: 16px;
  }

  .voice-button,
  .chat-input .primary-button {
    min-height: 42px;
    border-radius: 12px;
  }

  .voice-button {
    width: 40px;
    font-size: 16px;
  }

  .chat-input .primary-button {
    padding: 0 14px;
    font-size: 14px;
  }

  .typing-row {
    padding: 10px 12px;
    border-radius: 14px;
  }

  .voice-note {
    font-size: 11px;
  }

  .history-loader {
    font-size: 12px;
    padding: 8px 12px;
  }
}

@media (max-width: 380px) {
  .chat-main {
    padding: 10px;
  }

  .messages-panel {
    padding: 8px;
  }

  .chat-input {
    padding: 8px 10px;
  }

  .chat-input input {
    min-height: 38px;
    font-size: 14px;
  }

  .chat-input .primary-button {
    padding: 0 10px;
    font-size: 13px;
  }
}
</style>
