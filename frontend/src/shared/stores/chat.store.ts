import { defineStore } from 'pinia'
import { backendApi } from '@/shared/api/backendApi'
import { mockApi } from '@/shared/api/mockApi'
import { useAuthStore } from '@/shared/stores/auth.store'
import type { ChatMessage } from '@/shared/types'

export const useChatStore = defineStore('chat', {
  state: () => ({
    messages: [] as ChatMessage[],
    isAnswering: false,
    backendConnected: false,
  }),

  actions: {
    async loadInitialData() {
      this.messages = await mockApi.getMessages()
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
