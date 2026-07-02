import { defineStore } from 'pinia'
import { backendApi } from '@/shared/api/backendApi'
import { mockApi } from '@/shared/api/mockApi'
import { useAuthStore } from '@/shared/stores/auth.store'
import { playSingletonAudio, stopAudio } from '@/shared/utils/audioPlayer'
import type { ChatMessage } from '@/shared/types'

function playAnswerAudio(message: ChatMessage) {
  playSingletonAudio(message.audioUrl)
}

export const useChatStore = defineStore('chat', {
  state: () => ({
    messages: [] as ChatMessage[],
    isAnswering: false,
    backendConnected: false,
    isHistoryLoading: false,
  }),

  actions: {
    resetSession() {
      stopAudio()
      this.messages = []
      this.isAnswering = false
      this.backendConnected = false
      this.isHistoryLoading = false
    },

    async loadInitialData() {
      const authStore = useAuthStore()
      this.isHistoryLoading = true

      try {
        this.messages = await backendApi.getChatHistory(authStore.userId)
        this.backendConnected = true
        return
      } catch {
        this.backendConnected = false
      } finally {
        this.isHistoryLoading = false
      }

      this.messages = await mockApi.getMessages()
    },

    async clearHistory() {
      const authStore = useAuthStore()
      this.messages = []
      if (!this.backendConnected) return

      try {
        await backendApi.clearChatHistory(authStore.userId)
      } catch {
        this.backendConnected = false
      }
    },

    async sendMessage(text: string) {
      const trimmed = text.trim()
      if (!trimmed) return

      this.messages.push({
        id: `msg-${crypto.randomUUID()}`,
        role: 'user',
        text: trimmed,
        createdAt: new Date().toISOString(),
      })

      this.isAnswering = true
      const authStore = useAuthStore()

      try {
        const answer = await backendApi.sendChat(trimmed, authStore.userId)
        this.messages.push(answer)
        playAnswerAudio(answer)
        this.backendConnected = true
      } catch {
        this.backendConnected = false
        this.messages.push({
          id: `msg-${crypto.randomUUID()}`,
          role: 'assistant',
          text: 'Backend сейчас недоступен, поэтому показываю моковый ответ. После запуска FastAPI здесь будет ответ по доступной базе знаний.',
          createdAt: new Date().toISOString(),
        })
      } finally {
        this.isAnswering = false
      }
    },
  },
})
