import { defineStore } from 'pinia'
import { mockApi } from '@/shared/api/mockApi'
import type { ChatMessage } from '@/shared/types'

export const useChatStore = defineStore('chat', {
  state: () => ({
    messages: [] as ChatMessage[],
    isAnswering: false,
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

      window.setTimeout(() => {
        this.messages.push({
          id: `msg-${crypto.randomUUID()}`,
          role: 'assistant',
          text: 'Пока это моковый ответ. После подключения backend сюда придёт ответ RAG-системы с найденными источниками из базы знаний.',
          createdAt: new Date().toISOString(),
        })
        this.isAnswering = false
      }, 650)
    },
  },
})
