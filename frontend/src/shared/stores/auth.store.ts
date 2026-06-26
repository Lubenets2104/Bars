import { defineStore } from 'pinia'
import type { UserProfile } from '@/shared/types'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    isAuthorized: false,
    user: null as UserProfile | null,
  }),

  actions: {
    login(name = 'Стажёр') {
      this.isAuthorized = true
      this.user = {
        name,
        role: 'Frontend Intern',
        department: 'Практика по программированию',
      }
    },

    logout() {
      this.isAuthorized = false
      this.user = null
    },
  },
})
