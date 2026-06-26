import { defineStore } from 'pinia'
import type { UserProfile } from '@/shared/types'

const AUTH_PROFILE_KEY = 'onboardai.authProfile.v7'

function readStoredProfile(): UserProfile | null {
  try {
    const rawProfile = localStorage.getItem(AUTH_PROFILE_KEY)
    return rawProfile ? JSON.parse(rawProfile) as UserProfile : null
  } catch {
    return null
  }
}

export const useAuthStore = defineStore('auth', {
  state: () => {
    const storedUser = readStoredProfile()

    return {
      isAuthorized: Boolean(storedUser),
      user: storedUser,
    }
  },

  actions: {
    login(name = 'Стажёр') {
      this.isAuthorized = true
      this.user = {
        name,
        role: 'Frontend Intern',
        department: 'Практика по программированию',
      }

      localStorage.setItem(AUTH_PROFILE_KEY, JSON.stringify(this.user))
    },

    logout() {
      this.isAuthorized = false
      this.user = null
      localStorage.removeItem(AUTH_PROFILE_KEY)
    },
  },
})
