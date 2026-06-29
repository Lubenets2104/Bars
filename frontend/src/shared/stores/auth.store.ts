import { defineStore } from 'pinia'
import { backendApi } from '@/shared/api/backendApi'
import type { UserProfile } from '@/shared/types'

const AUTH_PROFILE_KEY = 'onboardai.authProfile.v9'

const fallbackUsers: UserProfile[] = [
  {
    id: 'user-intern',
    name: 'Семён Лубенец',
    email: 'semen.lubenets@bars.local',
    role: 'intern',
    roleLabel: 'Стажёр',
    department: 'Продуктовая команда',
    position: 'Фронтенд-стажёр',
  },
  {
    id: 'user-super-admin',
    name: 'Алексей Громов',
    email: 'alexey.gromov@bars.local',
    role: 'super_admin',
    roleLabel: 'Суперадминистратор',
    department: 'Руководство',
    position: 'Операционный директор',
  },
]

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
      user: storedUser as UserProfile | null,
      users: [] as UserProfile[],
      isLoadingUsers: false,
      backendAvailable: false,
    }
  },

  getters: {
    userId(state): string {
      return state.user?.id ?? 'user-intern'
    },
  },

  actions: {
    async loadUsers() {
      this.isLoadingUsers = true
      try {
        this.users = await backendApi.getUsers()
        this.backendAvailable = true
      } catch {
        this.users = fallbackUsers
        this.backendAvailable = false
      } finally {
        this.isLoadingUsers = false
      }
    },

    async loginAs(userId: string) {
      try {
        this.user = await backendApi.login(userId)
        this.backendAvailable = true
      } catch {
        this.user = this.users.find((item) => item.id === userId) ?? fallbackUsers[0]
        this.backendAvailable = false
      }

      this.isAuthorized = true
      localStorage.setItem(AUTH_PROFILE_KEY, JSON.stringify(this.user))
    },

    login(name = 'Стажёр') {
      const user = this.users.find((item) => item.name === name) ?? {
        ...fallbackUsers[0],
        name,
      }

      this.isAuthorized = true
      this.user = user
      localStorage.setItem(AUTH_PROFILE_KEY, JSON.stringify(this.user))
    },

    logout() {
      this.isAuthorized = false
      this.user = null
      localStorage.removeItem(AUTH_PROFILE_KEY)
    },
  },
})
